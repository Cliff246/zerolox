
add 32 W registers and 8 C registers 

W registers are 64 bit (upto 128 bit in w128)
C registers are condition registers, that allow conditional execution and work 

c0 -c7
w0 - w32

4 bit modifer for size fields, 
3 bit size data, 1 bit lo, hi. 
6 bytes in size. 
3 parcels

addw
subw 
divw w1:32hi, w2:16h, w3:16l

vector registers are supposed to work with wide registers, 

wide registers do not replace the regular register file.
wide registers perform scaled, conditional, precision numerical capacity. 
they also act as spill space for the regular set of register.

wide registers are one lane. they do not operate on multiple values at a time in lanes. 
each wide register is one lane

wide registers use a lo, hi system for data size.

8lo, 8hi
16lo, 16hi
32lo, 32hi
64lo, 64hi(not in w64)
128lo, ...


 0:7   8:15  16:23 24:31 32:39 40:47 48:55 56:63
[8LO]  [8HI]
[16LO      ] [16HI      ]
[32LO                   ][32HI                  ]
[64LO                                           ]




conditions capactiy for integer work loads
zero, carry, overflow, etc




condition capacity for floating point work loads

nan, infinity, zero, etc.

supports float 16 to float64(float128)


fixed point arithmetic is supported as well

bitfield manipulation with precision.


------------

vector registers use WIDE registers as paramaters in general. 

condition flags are used by both WIDE and VECTOR registers.

the goal is to avoid branches with conditional execution, to accelerate math kernals and to support advanced vector capacity.

regular file can manipulate them, issue loads and convert them in.

the floating point unit exists and works on WIDE registers and vector registers. 

that means zerolox at it's peak has 32R registers, 32W registers, 32V registers, 8C registers and 16S registers(system)


the vector registers are designed to work very similarly to W registers. W registers support capacity that in other ISA's V registers contain. like wide arithmetic and such.
WIDE registers shouldn't be viewed as indexable like a vector with lanes.

WIDE registers don't clean themselves on operation, an 8 bit add retains the upper bits.

i am uncertain about 




