#!/usr/bin/env python3
"""Assemble hand-coded ABI-compatible replacements and link using the reference frontend."""
import hashlib
import pathlib
import re
import subprocess
import sys
import tempfile

here = pathlib.Path(__file__).resolve().parent
reference = pathlib.Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else here.parent / "reference"
if len(sys.argv) == 2 and not reference.exists():
    reference = here.parent / "zlx-language-native"
repo = pathlib.Path(sys.argv[1]).resolve()
output = here / "compiler-handcoded.bin"

# Native replacements depend on procedure signatures and exact global offsets.
# Reject a changed reference rather than silently linking an incompatible image.
expected = {
    "compiler.tiny": "682fe08b20df3ac0673c21df8e910cc7b63d41ebe657b7af919e31eff35446d3",
    "bootstrap.c": "674cc76de8fbdbf5269f345c6ee645db4d5b5a21ad1ec3b26f1f5249bdbecf39",
}
for name, digest in expected.items():
    if hashlib.sha256((reference / name).read_bytes()).hexdigest() != digest:
        sys.exit(f"Reference {name} changed; re-audit handwritten ABI before rebuilding")
names = "sz al sign scalar spill width round em one minor mov get imm sh scan kw eqname find idtoken getpart sbase alu delta norm mem patch jump branchfalse pushreg popreg topval parse_number pushval popval new_symbol typepart readtype variable expression main builtin_type block cond otherwise closeblock string".split()

with tempfile.TemporaryDirectory() as d:
    temp = pathlib.Path(d)
    result = subprocess.run(
        [sys.executable, str(repo / "experiments/tobe/assembler"), str(here / "core.zlx"), "-o", str(temp / "core.bin")],
        check=True, stdout=subprocess.PIPE, text=True,
    )
    labels = {name: int(addr, 16) for name, addr in re.findall(r"^(\w+): 0x([0-9a-f]+)$", result.stdout, re.M)}
    data = (temp / "core.bin").read_bytes()
    assert len(data) % 2 == 0
    words = [int.from_bytes(data[i:i+2], "little") for i in range(0, len(data), 2)]
    blob = "static const uint16_t hand_words[]={" + ",".join(hex(w) for w in words) + "};\n"
    blob += "static const struct {const char *name; unsigned offset;} hand_procs[]={\n"
    blob += ",\n".join('{"%s",%d}' % (name, labels[name]//2) for name in names) + "};\n"
    blob += "static const struct {const char *name; unsigned offset;} hand_externs[]={\n"
    blob += ",\n".join('{"%s",%d}' % (name[4:], addr//2) for name, addr in labels.items() if name.startswith("ext_")) + "};\n"
    blob += "static unsigned hand_base;\nstatic int hand_replace=-1;\n"
    source = (reference / "bootstrap.c").read_text()
    def replace(old, new):
        global source
        assert source.count(old) == 1, old
        source = source.replace(old, new)
    replace("static unsigned n;", "static unsigned n;\n" + blob)
    replace("p->type=t;p->at=n;p->nargs=0;", """p->type=t;p->at=n;p->nargs=0;
    hand_replace=-1;
    for(unsigned i=0;i<sizeof(hand_procs)/sizeof(*hand_procs);++i)
        if(!strcmp(p->name,hand_procs[i].name))
        {
            hand_replace=(int)i;
            p->at=hand_base+hand_procs[i].offset;
            break;
        }""")
    replace("unsigned entry=jump(OP_B21,0);", """unsigned entry=jump(OP_B21,0);
    hand_base=n;
    for(unsigned i=0;i<sizeof(hand_words)/sizeof(*hand_words);++i)
        emit(hand_words[i]);""")
    replace("""\t\t\telse if(is("end"))
\t\t\t{
\t\t\t\tprologue();""", """            else if(hand_replace>=0)
            {
                unsigned nested=1;
                do
                {
                    if(is("if")||is("while")) ++nested;
                    if(is("end")) --nested;
                    if(!nested) break;
                    if(!next()) fail("unclosed replaced procedure");
                }while(1);
                ns=locals_start;
                in_proc=false;
                hand_replace=-1;
            }
            else if(is("end"))
            {
                prologue();""")
    replace("patch(entry,main->at);", """patch(entry,main->at);
    for(unsigned i=0;i<sizeof(hand_externs)/sizeof(*hand_externs);++i)
        patch(hand_base+hand_externs[i].offset,procs[find_proc(hand_externs[i].name)].at);""")
    # Compiler input is the reference compiler source, not user programs.
    (temp / "link.c").write_text(source)
    subprocess.run(["cc", "-std=c11", "-Os", "-Wall", "-Wextra", "-Werror", "-Wno-misleading-indentation", "-I"+str(reference),
                    str(temp / "link.c"), "-o", str(temp / "link")], check=True)
    subprocess.run([str(temp / "link"), str(reference / "compiler.tiny"), str(output)], check=True)
    print(f"{len(names)} handwritten replacements, {len(data)} native bytes in core.zlx")
