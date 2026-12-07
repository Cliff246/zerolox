# ZLX-9: Region-relative addressing — research references

Status: ZLX-9 design direction; details provisional. Not a specification of earlier generations or an implemented hypervisor.

## References

- Simon Gerber, Gerd Zellweger, Reto Achermann, Kornilios Kourtis, Timothy Roscoe, Dejan Milojicic, *Not Your Parents' Physical Address Space* (HotOS 2015). https://barrelfish.org/publications/pas_hotos15.pdf — sections 2–4: multiple physical address spaces, region mappings, resource naming and capability resolution/revocation.
- Reto Achermann, Lukas Humbel, David Cock, Timothy Roscoe, *Formalizing Memory Accesses and Interrupts* (MARS 2017), DOI 10.4204/EPTCS.244.4. https://arxiv.org/abs/1703.06571 — decoding networks, real heterogeneous hardware, interrupt routing and translation layers.
- Reto Achermann, doctoral dissertation (2020), https://retoachermann.ch/static/thesis/2020-achermann-oma.pdf — chapters 5–7: dynamic decoding networks, authority, Barrelfish/MAS implementation and evaluation.
- RISC-V privileged architecture, Hypervisor extension v1.0, https://docs.riscv.org/reference/isa/priv/hypervisor — conventional two-stage translation and protection as a comparison baseline.
- RISC-V IOMMU specification, https://docs.riscv.org/reference/iommu/iommu_data_structures.html — device-side translation and guest isolation.

## Direction

ZLX-9 adopts region-relative physical addressing as a design direction. Ordinary loads/stores use the current process address space; explicit region loads/stores (provisionally ldr/str) select a banked region described by system state. A region identifier is context-relative, not a globally meaningful device number. At reset, the initial context must expose internal boot memory. RAM and MMIO can both be translation destinations; specialized architectural resources such as the arena need not have memory aliases.

## Transition from R32

Keep ZLX-1 through ZLX-8 on a conventional memory/system model. Do not require existing software to understand a region namespace. For ZLX-9 evaluate a conventional flat physical-address view implemented as a mapping onto regions, so a native Linux port can retain normal page-frame and MMIO abstractions. R32 user compatibility should preserve its existing address semantics; legacy kernel compatibility is a separate question. Do not fix descriptor formats, opcode allocations, or translation depth until tested.

## Virtualization

The cited decoding-net model can describe successive translation stages, including virtualization-related translations; the dissertation adds authority to configure mappings. It does not establish that a ZLX-9 implementation provides secure or efficient arbitrary nested hypervisors.

A proposed invariant: a child context may expose only resources and access rights delegated by its parent. Explicit region operations bypass only the child process's ordinary translation, never the parent's authorization or translation. A guest's default region is its own context state. A parent must be able to revoke mappings and invalidate cached translations, including device/DMA access. Resolve aliases to a canonical backing identity for cache coherence; preserve memory attributes and ordering. Bound hardware walks or compose mappings in software, and reject cycles. Define fault attribution, interrupt routing and context switching before claiming nested virtualization support.

Validation targets: conventional flat map equivalence; R32 address behavior; parent/child/grandchild region remapping and denied accesses; guest attempts to access host control registers; alias coherence; revocation with outstanding DMA; bounded translation failures; boot without initialized external RAM.

This is a research and design note, not a claim that any of these mechanisms are implemented.
