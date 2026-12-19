// Prototype single-pass compiler for ZLX-1 v7.
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <ctype.h>
#include <errno.h>
#include <stdarg.h>
#include "opcodes.h"

enum { Z0=0, AC=1, SP=2, RP=3, T0=8, T1=9, T2=10, T3=11, T4=12, T5=13, S0=14, GB=21, FS=22, FP=23 };
enum { VOID, U8, U16, U32, I8, I16, I32, PTR, FIRST_STRUCT };
enum { GLOBAL, LOCAL, FIELD };
enum { IF_COND, IF_BODY, ELSE_BODY, WHILE_COND, WHILE_BODY };
enum { MAX_TYPES=64, MAX_SYMBOLS=256, MAX_PROCS=64, MAX_ARGS=16, MAX_DEPTH=64, MAX_WORDS=32767, PTR_BASE=64 };

typedef struct
{
	char name[32];
	unsigned size, align, first, count;
}Type;

typedef struct
{
	char name[32];
	unsigned type, count, offset, scope;
}Symbol;

typedef struct
{
	char name[32];
	unsigned type, at, nargs, args[MAX_ARGS];
}Proc;

typedef struct
{
	unsigned kind, start, patch;
}Block;

static Type types[MAX_TYPES] = {
	{"void",0,1,0,0}, {"u8",1,1,0,0}, {"u16",2,2,0,0}, {"u32",4,2,0,0},
	{"i8",1,1,0,0}, {"i16",2,2,0,0}, {"i32",4,2,0,0}, {"ptr",4,2,0,0}
};
static Symbol symbols[MAX_SYMBOLS];
static Proc procs[MAX_PROCS];
static Block blocks[MAX_DEPTH];
static unsigned nt=FIRST_STRUCT, ns, np, nb;
static unsigned eval[MAX_DEPTH], depth, max_depth, max_spill, frame_bytes, global_bytes;
static unsigned locals_start, current_proc, phase, struct_type;
static bool in_proc, in_struct, last_ret;
static uint16_t code[MAX_WORDS];
static unsigned n;
static int recent_spill=-1;
static char tok[512];
static bool quoted;
static unsigned tok_len;
static const char *source, *cursor, *token_start;

static void fail(const char *fmt, ...)
{
	unsigned line=1,col=1;
	for(const char *p=source;p<token_start;++p)
	{
		if(*p=='\n') { ++line; col=1; }
		else ++col;
	}
	fprintf(stderr,"%u:%u: ",line,col);
	va_list ap;
	va_start(ap,fmt);
	vfprintf(stderr,fmt,ap);
	va_end(ap);
	fputc('\n',stderr);
	exit(1);
}

static bool next(void)
{
	while(*cursor)
	{
		if(isspace((unsigned char)*cursor)) ++cursor;
		else if(*cursor=='#')
			while(*cursor && *cursor!='\n') ++cursor;
		else break;
	}
	token_start=cursor;
	tok_len=0;
	quoted=*cursor=='"';
	if(quoted)
	{
		++cursor;
		while(*cursor && *cursor!='"')
		{
			unsigned char c=*cursor++;
			if(c=='\\')
			{
				c=*cursor++;
				if(c=='n') c='\n';
				else if(c=='t') c='\t';
				else if(c!='\\' && c!='"') fail("unsupported string escape");
			}
			if(tok_len>=sizeof(tok)-1) fail("string too long");
			tok[tok_len++]=c;
		}
		if(*cursor!='"') fail("unterminated string");
		++cursor;
	}
	else
	{
		while(*cursor && !isspace((unsigned char)*cursor) && *cursor!='#')
		{
			if(tok_len>=sizeof(tok)-1) fail("token too long");
			tok[tok_len++]=*cursor++;
		}
	}
	tok[tok_len]=0;
	return quoted || tok_len;
}

static void need(void)
{
	if(!next() || quoted) fail("expected token");
}

static bool is(const char *name) { return !quoted && !strcmp(tok,name); }

static void name_copy(char *dest, const char *s)
{
	if(!*s || strlen(s)>=32 || !(isalpha((unsigned char)*s)||*s=='_')) fail("invalid name: %s",s);
	for(const char *p=s;*p;++p)
		if(!isalnum((unsigned char)*p)&&*p!='_') fail("invalid name: %s",s);
	strcpy(dest,s);
}

static unsigned lookup_type(const char *s)
{
	for(unsigned i=0;i<nt;++i)
		if(!strcmp(types[i].name,s)) return i;
	if(!strncmp(s,"ptr.",4))
	{
		unsigned t=lookup_type(s+4);
		if(t==VOID || t>=PTR_BASE) fail("invalid pointee type");
		return PTR_BASE+t;
	}
	fail("unknown type: %s",s);
	return 0;
}

static bool signed_type(unsigned t) { return t>=I8 && t<=I32; }
static bool pointer_type(unsigned t) { return t==PTR || t>=PTR_BASE; }
static unsigned size_of(unsigned t) { return t>=PTR_BASE?4:types[t].size; }
static unsigned align_of(unsigned t) { return t>=PTR_BASE?2:types[t].align; }
static bool scalar(unsigned t) { return t>VOID && (t<FIRST_STRUCT || t>=PTR_BASE); }
static unsigned round_up(unsigned n,unsigned a) { return (n+a-1)&~(a-1); }
static unsigned spill_size(unsigned t) { return size_of(t)>2?4:2; }
static unsigned width(unsigned t) { return size_of(t)==4?2:size_of(t)==2?1:0; }

static bool number(const char *s,uint32_t *v,unsigned *type)
{
	char *end;
	if(!*s || (!isdigit((unsigned char)*s) && !(*s=='-' && isdigit((unsigned char)s[1])))) return false;
	errno=0;
	if(*s=='-')
	{
		long long x=strtoll(s,&end,s[1]=='0' && (s[2]=='x'||s[2]=='X')?16:10);
		if(*end || errno || x<INT32_MIN) fail("invalid integer: %s",s);
		*v=(uint32_t)x;
		*type=x>=-32768?I16:I32;
	}
	else
	{
		unsigned long long x=strtoull(s,&end,s[0]=='0' && (s[1]=='x'||s[1]=='X')?16:10);
		if(*end || errno || x>UINT32_MAX) fail("invalid integer: %s",s);
		*v=(uint32_t)x;
		*type=x<=65535?U16:U32;
	}
	return true;
}

static void emit(unsigned p)
{
	if(n==MAX_WORDS) fail("output full");
	code[n++]=(uint16_t)p;
}
static void one(unsigned op,unsigned r) { emit((op<<6)|(r<<1)); }
static void minor(unsigned op,unsigned a,unsigned b) { emit((op<<11)|(a<<6)|(b<<1)|1); }
static void mv(unsigned d,unsigned s) { if(d!=s) minor(0,d,s); }

static void get(unsigned r,uint32_t v)
{
	if(!v) mv(r,Z0);
	else if(r==AC && (v<=511 || v>=0xfffffe00u)) emit(0x2001|((v&1023)<<1));
	else if(v<=32) emit((CLASS_GET_POS<<11)|((v-1)<<6)|(r<<1));
	else if(v>=0xffffffe0u) emit((CLASS_GET_NEG<<11)|((0u-v-1)<<6)|(r<<1));
	else if(v<=65535) { one(OP_GET16,r); emit(v); }
	else { one(OP_GET32,r); emit(v>>16); emit(v); }
}
static void alu(unsigned op,unsigned d,unsigned a,unsigned b)
{
	if(d==AC && op==OP_ADD) minor(1,a,b);
	else if(d==AC && op==OP_SUB) minor(3,a,b);
	else if(op==OP_ADD && a==AC) minor(2,d,b);
	else if(op==OP_ADD && b==AC) minor(2,d,a);
	else { one(op,a); emit((d<<11)|(b<<1)); }
}
static void imm(unsigned op,unsigned d,unsigned r,unsigned v)
{
	v &= 2047;
	one(op,r);
	emit(((v>>1)<<6)|(d<<1)|(v&1));
}
static void offset(unsigned r,int off)
{
	if(!off) return;
	if(off>=-32 && off<=32)
	{
		unsigned mag=off<0?-off:off;
		emit(((off<0?CLASS_DEC:CLASS_INC)<<11)|((mag-1)<<6)|(r<<1));
	}
	else if(off>=-1024 && off<=1023) imm(OP_ADDI,r,r,(unsigned)off);
	else { get(T3,(uint32_t)off); alu(OP_ADD,r,r,T3); }
}
static void shift(unsigned r,unsigned bits,bool right,bool arith)
{
	if(!bits) return;
	emit(((right?(arith?CLASS_SHIFT_ARITH:CLASS_SHIFT_RIGHT):CLASS_SHIFT_LEFT)<<11)|((bits-1)<<6)|(r<<1));
}
static void normalize(unsigned type,unsigned r)
{
	if(size_of(type)==4) return;
	if(signed_type(type)) imm(OP_SEXT,r,r,size_of(type)*8);
	else if(size_of(type)==1) imm(OP_ANDI,r,r,255);
	else { shift(r,16,false,false); shift(r,16,true,false); }
}
static void mem(unsigned store,unsigned w,unsigned r,unsigned base,unsigned off)
{
	if(off>255)
	{
		get(T3,off);
		alu(OP_ADD,T3,base,T3);
		base=T3;
		off=0;
	}
	if(r==AC && off<8u*(1u<<w) && !(off&((1u<<w)-1)))
		emit(((store?11:9)<<11)|(w<<9)|((off>>w)<<6)|(base<<1)|1);
	else if(base==AC && off<8u*(1u<<w) && !(off&((1u<<w)-1)))
		emit(((store?12:10)<<11)|(w<<9)|((off>>w)<<6)|(r<<1)|1);
	else
	{
		one(store?OP_ST:OP_LD,base);
		emit(((off>>4)<<11)|(w<<9)|(((off>>1)&7)<<6)|(r<<1)|(off&1));
	}
}
static unsigned jump(unsigned op,unsigned dest)
{
	unsigned at=n;
	emit(0);emit(0);
	unsigned disp=(dest-at)&0x1fffff;
	code[at]=(op<<6)|((disp>>16)<<1);
	code[at+1]=disp;
	return at;
}
static void patch(unsigned at,unsigned dest)
{
	unsigned disp=(dest-at)&0x1fffff;
	code[at]=(code[at]&0xffc0)|((disp>>16)<<1);
	code[at+1]=disp;
}
static unsigned false_branch(void)
{
	// If AC != 0, skip two-parcel unconditional branch.
	emit(0x4001|(3<<1));
	return jump(OP_B21,0);
}
static void push_reg(unsigned type,unsigned reg) { one(spill_size(type)==4?OP_PUSH32:OP_PUSH16,reg); }
static void pop_reg(unsigned type,unsigned reg) { one(spill_size(type)==4?OP_POP32:OP_POP16,reg); if(signed_type(type)) normalize(type,reg); }
static void check_depth(unsigned k) { if(depth<k) fail("evaluation stack underflow"); }
static void note_depth(void)
{
	if(depth>max_depth) max_depth=depth;
	unsigned spill=0;
	for(unsigned i=0;i+1<depth;++i) spill+=spill_size(eval[i]);
	if(spill>max_spill) max_spill=spill;
}
static void push_type(unsigned t)
{
	if(!scalar(t)||depth==MAX_DEPTH) fail("invalid evaluation stack value or depth");
	if(depth) push_reg(eval[depth-1],AC);
	eval[depth++]=t;
	note_depth();
}
static unsigned pop_type(void)
{
	check_depth(1);
	unsigned t=eval[--depth];
	if(depth) pop_reg(eval[depth-1],AC);
	return t;
}
static void empty(void) { if(depth) fail("expected empty evaluation stack"); }

static Symbol *find_var(const char *name)
{
	for(unsigned i=ns;i>0;--i)
	{
		Symbol *s=&symbols[i-1];
		if(s->scope==FIELD || (s->scope==LOCAL && !in_proc)) continue;
		if(!strcmp(s->name,name)) return s;
	}
	fail("unknown variable: %s",name);
	return NULL;
}
static Symbol *field(unsigned t,const char *name)
{
	if(t<FIRST_STRUCT || t>=PTR_BASE) fail("not a structure");
	for(unsigned i=types[t].first;i<types[t].first+types[t].count;++i)
		if(!strcmp(symbols[i].name,name)) return &symbols[i];
	fail("unknown field: %s",name);
	return NULL;
}
static unsigned base_of(Symbol *s) { return s->scope==LOCAL?FP:GB; }
static unsigned find_proc(const char *name)
{
	for(unsigned i=0;i<np;++i)
		if(!strcmp(procs[i].name,name)) return i;
	fail("unknown procedure: %s",name);
	return 0;
}

static void parse_ident(const char **p,char *out)
{
	unsigned len=0;
	while(isalnum((unsigned char)**p)||**p=='_')
	{
		if(len>=31) fail("name too long");
		out[len++]=*(*p)++;
	}
	out[len]=0;
	if(!len) fail("expected identifier");
}

// Keep the common scalar access compact. Materialize addresses only for complex paths.
typedef struct { unsigned type,count,base,off; }Ref;
static void materialize(Ref *r)
{
	if(r->base!=T0) mv(T0,r->base);
	offset(T0,r->off);
	r->base=T0;
	r->off=0;
}
static Ref reference(const char *p)
{
	char name[32];
	parse_ident(&p,name);
	Symbol *s=find_var(name);
	Ref r={s->type,s->count,base_of(s),s->offset};
	while(*p)
	{
		if(*p=='[')
		{
			++p;
			char idx[32];
			parse_ident(&p,idx);
			if(*p++!=']') fail("expected ]");
			if(pointer_type(r.type))
			{
				if(r.type==PTR) fail("index a typed pointer");
				mem(0,2,T0,r.base,r.off);
				r=(Ref){r.type-PTR_BASE,0,T0,0};
			}
			else if(!r.count) fail("not an array");
			uint32_t v;
			unsigned ty;
			unsigned stride=size_of(r.type);
			if(number(idx,&v,&ty))
			{
				if(r.count && v>=r.count) fail("array index out of bounds");
				if(v>65535/stride) fail("index too large");
				r.off+=v*stride;
			}
			else
			{
				materialize(&r);
				Symbol *isym=find_var(idx);
				if(!scalar(isym->type)||isym->count) fail("invalid index");
				mem(0,width(isym->type),T1,base_of(isym),isym->offset);
				if(signed_type(isym->type)) normalize(isym->type,T1);
				// Constant multiply, no hardware multiplier.
				if((stride&(stride-1))==0)
				{
					unsigned sh=0;
					while((1u<<sh)<stride) ++sh;
					shift(T1,sh,false,false);
				}
				else
				{
					mv(T2,Z0);
					for(unsigned k=stride;k;k>>=1)
					{
						if(k&1) alu(OP_ADD,T2,T2,T1);
						if(k>1) shift(T1,1,false,false);
					}
					mv(T1,T2);
				}
				alu(OP_ADD,T0,T0,T1);
			}
			r.count=0;
		}
		else if(*p=='.'||(*p=='-'&&p[1]=='>'))
		{
			if(*p=='-')
			{
				if(r.type<PTR_BASE||r.count) fail("-> requires a typed pointer");
				mem(0,2,T0,r.base,r.off);
				r=(Ref){r.type-PTR_BASE,0,T0,0};
				p+=2;
			}
			else ++p;
			if(r.count) fail("index array before accessing member");
			parse_ident(&p,name);
			Symbol *f=field(r.type,name);
			r.type=f->type;r.count=f->count;r.off+=f->offset;
		}
		else fail("invalid reference suffix");
	}
	return r;
}

static void access(void)
{
	char operation=tok[0];
	// Spill before calculating address (T0/T1/T2 are free scratch).
	if(operation=='@') check_depth(1);
	else if(depth)
	{
		if(operation=='$' && !strchr(tok,'[') && !strstr(tok,"->"))
			recent_spill=(int)n;
		push_reg(eval[depth-1],AC);
	}
	Ref r=reference(tok+1);
	if(operation=='&')
	{
		materialize(&r);
		mv(AC,T0);
		if(depth==MAX_DEPTH) fail("stack depth");
		eval[depth++]=PTR_BASE+r.type;
	}
	else
	{
		if(r.count||!scalar(r.type)) fail("aggregate requires address or member");
		if(operation=='$')
		{
			mem(0,width(r.type),AC,r.base,r.off);
			if(signed_type(r.type)) normalize(r.type,AC);
			if(depth==MAX_DEPTH) fail("stack depth");
			eval[depth++]=r.type;
		}
		else
		{
			mem(1,width(r.type),AC,r.base,r.off);
			pop_type();
		}
	}
	note_depth();
}

static void declare(unsigned scope,bool arg)
{
	need();
	unsigned type=lookup_type(tok);
	if(type==VOID || !size_of(type)) fail("incomplete object type");
	need();
	char *tail=strchr(tok,'[');
	unsigned count=0;
	if(tail)
	{
		*tail++=0;
		char *end=strchr(tail,']');
		if(!end||end[1]) fail("invalid array declaration");
		*end=0;
		uint32_t v;unsigned ty;
		if(!number(tail,&v,&ty)||!v||v>32767) fail("invalid array length");
		count=v;
	}
	if(ns==MAX_SYMBOLS) fail("symbol table full");
	unsigned first=scope==FIELD?types[struct_type].first:scope==LOCAL?locals_start:0;
	for(unsigned i=first;i<ns;++i)
		if(symbols[i].scope==scope&&!strcmp(symbols[i].name,tok)) fail("duplicate name");
	Symbol *s=&symbols[ns++];
	name_copy(s->name,tok);
	s->type=type;s->count=count;s->scope=scope;
	unsigned *size=scope==FIELD?&types[struct_type].size:scope==LOCAL?&frame_bytes:&global_bytes;
	unsigned align=align_of(type);
	s->offset=round_up(*size,align);
	unsigned bytes=size_of(type)*(count?count:1);
	if(bytes>65535||s->offset+bytes>65535) fail("storage limit");
	*size=s->offset+bytes;
	if(scope==FIELD)
	{
		++types[struct_type].count;
		if(align>types[struct_type].align) types[struct_type].align=align;
	}
	if(arg)
	{
		Proc *p=&procs[current_proc];
		if(!scalar(type)||count||p->nargs==MAX_ARGS) fail("invalid argument");
		p->args[p->nargs++]=type;
	}
}

static void start_proc(void)
{
	if(in_proc||in_struct||np==MAX_PROCS) fail("invalid proc");
	need();
	unsigned t=lookup_type(tok);
	if(t!=VOID&&!scalar(t)) fail("aggregate return unsupported");
	need();
	for(unsigned i=0;i<np;++i) if(!strcmp(procs[i].name,tok)) fail("duplicate procedure");
	Proc *p=&procs[np];
	name_copy(p->name,tok);
	p->type=t;p->at=n;p->nargs=0;
	current_proc=np++;
	in_proc=true;phase=0;last_ret=false;frame_bytes=8;locals_start=ns;recent_spill=-1;
}
static void prologue(void)
{
	if(phase==2) return;
	phase=2;
	mem(1,2,RP,FS,0);
	mem(1,2,FP,FS,4);
	mv(FP,FS);
	offset(FS,round_up(frame_bytes,2));
	Proc *p=&procs[current_proc];
	for(unsigned i=p->nargs;i>0;--i)
	{
		Symbol *s=&symbols[locals_start+i-1];
		pop_reg(s->type,AC);
		mem(1,width(s->type),AC,FP,s->offset);
	}
}
static void ret(void)
{
	unsigned t=procs[current_proc].type;
	if(t==VOID) empty();
	else
	{
		if(depth!=1) fail("return requires one value");
		normalize(t,AC);
		depth=0;
	}
	mv(FS,FP);
	mem(0,2,RP,FS,0);
	mem(0,2,FP,FS,4);
	one(OP_J,RP);
	last_ret=true;
}
static void call(void)
{
	need();
	Proc *p=&procs[find_proc(tok)];
	check_depth(p->nargs);
	for(unsigned i=0;i<p->nargs;++i)
		if(spill_size(eval[depth-p->nargs+i])!=spill_size(p->args[i]))
			fail("argument width mismatch; cast explicitly");
	if(depth) push_reg(eval[depth-1],AC);
	jump(OP_BLINK21,p->at);
	depth-=p->nargs;
	if(p->type==VOID)
	{
		if(depth) pop_reg(eval[depth-1],AC);
	}
	else
	{
		if(depth==MAX_DEPTH) fail("stack depth");
		eval[depth++]=p->type;
		note_depth();
	}
}

static void control(unsigned kind)
{
	if(nb==MAX_DEPTH) fail("block nesting");
	empty();
	blocks[nb++]=(Block){kind,n,0};
}
static void condition(unsigned kind,unsigned body)
{
	if(!nb||blocks[nb-1].kind!=kind||depth!=1) fail("condition requires exactly one value");
	depth=0;
	blocks[nb-1].patch=false_branch();
	blocks[nb-1].kind=body;
}
static void close_block(void)
{
	empty();
	Block b=blocks[--nb];
	if(b.kind==WHILE_BODY) jump(OP_B21,b.start);
	else if(b.kind!=IF_BODY&&b.kind!=ELSE_BODY) fail("unfinished condition");
	patch(b.patch,n);
}

// Unsigned restoring division. Carry detects the 33rd remainder bit.
static void divide(bool remainder,unsigned type)
{
	mv(T2,AC); // divisor
	mv(T0,Z0); // quotient
	mv(T3,Z0); // remainder
	get(T4,32);
	unsigned loop=n;
	mv(T5,T3);
	shift(T5,31,true,false);
	shift(T3,1,false,false);
	mv(AC,T1);
	shift(AC,31,true,false);
	alu(OP_OR,T3,T3,AC);
	shift(T1,1,false,false);
	shift(T0,1,false,false);
	// Take subtraction when carry is set OR unsigned remainder >= divisor.
	alu(OP_CGEU,AC,T3,T2);
	one(OP_ORA,T5);
	unsigned skip=false_branch();
	alu(OP_SUB,T3,T3,T2);
	offset(T0,1);
	patch(skip,n);
	offset(T4,-1);
	mv(AC,T4);
	emit(0x3801|(3<<1));
	jump(OP_B21,loop);
	mv(AC,remainder?T3:T0);
	normalize(type,AC);
}

static void signed_divide(bool remainder,unsigned type)
{
	unsigned zero=false_branch();
	mv(T2,AC);
	alu(OP_CLT,AC,T1,Z0);
	mv(S0,AC);
	unsigned left_positive=false_branch();
	alu(OP_SUB,T1,Z0,T1);
	patch(left_positive,n);
	alu(OP_CLT,AC,T2,Z0);
	if(!remainder) one(OP_AXOR,S0);
	unsigned right_positive=false_branch();
	alu(OP_SUB,T2,Z0,T2);
	patch(right_positive,n);
	mv(AC,T2);
	divide(remainder,type);
	alu(OP_SUB,S0,Z0,S0);
	one(OP_XORA,S0);
	minor(3,AC,S0);
	normalize(type,AC);
	unsigned done=jump(OP_B21,0);
	patch(zero,n);
	if(remainder) mv(AC,T1);
	else get(AC,(uint32_t)-1);
	normalize(type,AC);
	patch(done,n);
}

static void binary(const char *name,int prior_spill)
{
	check_depth(2);
	unsigned right=eval[--depth], left=eval[depth-1];
	// Immediate local peephole: a plain literal/load/dup followed by a binary
	// operation does not need a trip through the external data bus.
	if(prior_spill>=0)
	{
		unsigned expected=((spill_size(left)==4?OP_PUSH32:OP_PUSH16)<<6)|(AC<<1);
		if(code[prior_spill]!=expected) fail("internal spill mismatch");
		code[prior_spill]=(T1<<6)|(AC<<1)|1; // mv t1, ac
	}
	else pop_reg(left,T1);
	unsigned t=size_of(left)>=size_of(right)?left:right;
	bool sign=signed_type(left)&&signed_type(right);
	unsigned op=0;
	if(!strcmp(name,"/")||!strcmp(name,"%"))
	{
		if(pointer_type(left)||pointer_type(right)||signed_type(left)!=signed_type(right))
			fail("division requires matching signedness; cast explicitly");
		if(signed_type(left)) signed_divide(!strcmp(name,"%"),t);
		else divide(!strcmp(name,"%"),t);
		eval[depth-1]=t;
		return;
	}
	if(!strcmp(name,"+")) op=OP_ADD;
	else if(!strcmp(name,"-")) op=OP_SUB;
	else if(!strcmp(name,"&")) op=OP_AND;
	else if(!strcmp(name,"|")) op=OP_OR;
	else if(!strcmp(name,"^")) op=OP_XOR;
	else if(!strcmp(name,"<<")) { op=OP_SHLL;t=left; }
	else if(!strcmp(name,">>")) { op=signed_type(left)?OP_SHRA:OP_SHRL;t=left; }
	else if(!strcmp(name,"=")) op=OP_CEQ;
	else if(!strcmp(name,"!=")) op=OP_CNEQ;
	else if(!strcmp(name,"<")||!strcmp(name,">")) op=sign?OP_CLT:OP_CLTU;
	else if(!strcmp(name,">=")||!strcmp(name,"<=")) op=sign?OP_CGE:OP_CGEU;
	else if(!strcmp(name,"*"))
	{
		// Shift/add loop, for all widths. No multiplier on ZLX-1.
		mv(T0,Z0);mv(T2,AC);
		unsigned loop=n;
		mv(AC,T2);
		emit(0x4001|(3<<1));
		unsigned done=jump(OP_B21,0);
		imm(OP_ANDI,AC,AC,1);
		emit(0x4001|(3<<1));
		unsigned skip=jump(OP_B21,0);
		alu(OP_ADD,T0,T0,T1);
		patch(skip,n);
		shift(T1,1,false,false);
		shift(T2,1,true,false);
		jump(OP_B21,loop);
		patch(done,n);
		mv(AC,T0);
		normalize(t,AC);
		eval[depth-1]=t;
		return;
	}
	else fail("unknown operator");
	if(!strcmp(name,">")||!strcmp(name,"<=")) alu(op,AC,AC,T1);
	else alu(op,AC,T1,AC);
	if(op>=OP_CLT&&op<=OP_CNEQ) t=U16;
	else normalize(t,AC);
	eval[depth-1]=t;
}

static void string_literal(void)
{
	push_type(PTR_BASE+U8);
	// PC at addpc is 6 bytes before string bytes (addpc + long branch).
	get(AC,6);
	one(OP_ADDPC,AC);
	unsigned skip=jump(OP_B21,0);
	for(unsigned i=0;i<=tok_len;i+=2)
	{
		unsigned a=i<tok_len?(unsigned char)tok[i]:0;
		unsigned b=i+1<tok_len?(unsigned char)tok[i+1]:0;
		emit(a|(b<<8));
	}
	patch(skip,n);
}
static void execute_token(void)
{
	uint32_t v;
	unsigned t;
	last_ret=false;
	int prior_spill=recent_spill;
	recent_spill=-1;
	if(quoted) string_literal();
	else if(number(tok,&v,&t))
	{
		if(depth) recent_spill=(int)n;
		push_type(t);get(AC,v);
	}
	else if((tok[0]=='$'||tok[0]=='@'||tok[0]=='&')&&tok[1]) access();
	else if(is("call")) call();
	else if(is("ret")) ret();
	else if(is("if")) control(IF_COND);
	else if(is("while")) control(WHILE_COND);
	else if(is("then")) condition(IF_COND,IF_BODY);
	else if(is("do")) condition(WHILE_COND,WHILE_BODY);
	else if(is("else"))
	{
		empty();
		if(!nb||blocks[nb-1].kind!=IF_BODY) fail("unexpected else");
		unsigned at=jump(OP_B21,0);
		patch(blocks[nb-1].patch,n);
		blocks[nb-1].patch=at;blocks[nb-1].kind=ELSE_BODY;
	}
	else if(is("dup")) { check_depth(1);recent_spill=(int)n;push_type(eval[depth-1]); }
	else if(is("drop")) pop_type();
	else if(is("swap")||is("over"))
	{
		check_depth(2);
		unsigned a=eval[depth-2],b=eval[depth-1];
		pop_reg(a,T1);
		if(is("swap"))
		{
			push_reg(b,AC);mv(AC,T1);
			eval[depth-2]=b;eval[depth-1]=a;
		}
		else
		{
			if(depth==MAX_DEPTH) fail("stack depth");
			push_reg(a,T1);push_reg(b,AC);mv(AC,T1);
			eval[depth++]=a;
			note_depth();
		}
	}
	else if(is("~")) { check_depth(1);imm(OP_XORI,AC,AC,2047);normalize(eval[depth-1],AC); }
	else if(is("ld8")||is("ld16")||is("ld32"))
	{
		check_depth(1);
		t=is("ld8")?U8:is("ld16")?U16:U32;
		mem(0,width(t),AC,AC,0);
		eval[depth-1]=t;
	}
	else if(is("st8")||is("st16")||is("st32"))
	{
		check_depth(2);t=is("st8")?U8:is("st16")?U16:U32;
		mv(T0,AC);pop_type();
		mem(1,width(t),AC,T0,0);
		pop_type();
	}
	else if(is("+")||is("-")||is("*")||is("/")||is("%")||is("&")||is("|")||is("^")||is("<<")||is(">>")||
		is("=")||is("!=")||is("<")||is(">")||is("<=")||is(">=")) binary(tok,prior_spill);
	else
	{
		t=lookup_type(tok);
		check_depth(1);
		if(!scalar(t)) fail("invalid cast");
		normalize(t,AC);
		eval[depth-1]=t;
	}
}

static void compile(const char *input)
{
	source=cursor=token_start=input;
	unsigned entry=jump(OP_B21,0);
	while(next())
	{
		if(in_struct)
		{
			if(is("local")) declare(FIELD,false);
			else if(is("end"))
			{
				Type *t=&types[struct_type];
				if(!t->size) fail("empty structure");
				t->size=round_up(t->size,t->align);
				in_struct=false;
			}
			else fail("expected local or end in struct");
		}
		else if(in_proc)
		{
			if(is("arg"))
			{
				if(phase!=0) fail("arguments must precede locals and body");
				declare(LOCAL,true);
			}
			else if(is("local"))
			{
				if(phase==2) fail("locals must precede body");
				phase=1;declare(LOCAL,false);
			}
			else if(is("end"))
			{
				prologue();
				if(nb) { close_block();last_ret=false;recent_spill=-1; }
				else
				{
					empty();
					if(!last_ret)
					{
						if(procs[current_proc].type!=VOID) fail("nonvoid procedure requires final ret");
						ret();
					}
					ns=locals_start;
					in_proc=false;
				}
			}
			else { prologue();execute_token(); }
		}
		else if(is("struct"))
		{
			if(nt==MAX_TYPES) fail("type table full");
			need();
			for(unsigned i=0;i<nt;++i) if(!strcmp(types[i].name,tok)) fail("duplicate type");
			struct_type=nt++;
			Type *t=&types[struct_type];
			name_copy(t->name,tok);t->first=ns;t->align=1;
			in_struct=true;
		}
		else if(is("global")) declare(GLOBAL,false);
		else if(is("proc")) start_proc();
		else fail("expected struct, global or proc");
	}
	if(in_proc||in_struct||nb) fail("unclosed scope");
	Proc *main=&procs[find_proc("main")];
	if(main->nargs) fail("main must have no arguments");
	patch(entry,main->at);
}

int main(int argc,char **argv)
{
	if(argc!=3) { fprintf(stderr,"usage: %s source output.bin\n",argv[0]);return 1; }
	static char input[65536];
	FILE *fp=fopen(argv[1],"rb");
	if(!fp) { perror(argv[1]);return 1; }
	size_t bytes=fread(input,1,sizeof(input)-1,fp);
	if(ferror(fp)||fgetc(fp)!=EOF) { fprintf(stderr,"source too large or unreadable\n");return 1; }
	fclose(fp);input[bytes]=0;
	compile(input);
	fp=fopen(argv[2],"wb");
	if(!fp) { perror(argv[2]);return 1; }
	for(unsigned i=0;i<n;++i)
	{
		if(fputc(code[i]&255,fp)==EOF||fputc(code[i]>>8,fp)==EOF) { perror(argv[2]);return 1; }
	}
	if(fclose(fp)) { perror(argv[2]);return 1; }
	printf("%zu source bytes -> %u native bytes; %u global bytes; max expression depth %u; %u cached-stack spill bytes\n",
		bytes,2*n,global_bytes,max_depth,max_spill);
	for(unsigned i=0;i<ns;++i)
		if(symbols[i].scope==GLOBAL) printf("global %s offset=%u size=%u\n",symbols[i].name,symbols[i].offset,
			size_of(symbols[i].type)*(symbols[i].count?symbols[i].count:1));
	return 0;
}
