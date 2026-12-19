NEWLINE = 10
DISPLAY = 0xffff2000
FRAME_CAPACITY = 1518

NIC_COMMAND = 0xffff0001
NIC_TX_LENGTH = 0xffff0004
NIC_TX_BUFFER = 0xffff0800

NIC_STATUS = 0xffff0000
NIC_RX_LENGTH = 0xffff0002
NIC_RX_BUFFER = 0xffff1000

MAC_LOCAL_32_ADDRESS_TOP = 0x00000002
MAC_LOCAL_16_ADDRESS_BOT = 0x0100

MAC_PEER_32_ADDRESS_TOP = 0x00000002
MAC_PEER_16_ADDRESS_BOT = 0x0200

EXPERIMENT_ETHER_TYPE = 0xb588

start:
	get sp, 0x1000
//bcall with nothing
	bcall10 #copy_static_message

	get a1, 60
	get a0, &ethernet_rx_frame
	bcall10 #dumphex

//set the lentth
	get t0, $NIC_TX_LENGTH
	geta 60
	sta.16 [t0]






//memcpy ethernet frame fully
	get a0, $NIC_TX_BUFFER
	get a1, &ethernet_rx_frame
	get a2, 14 + 12
	blink21 #memcpy

//set command
	get t0, $NIC_COMMAND
	geta 1
	sta.8 [t0]


exit:
	b #exit

//----------------------------------

//takes the "message" and applies it to the ethernet_rx_frame
copy_static_message:

//starts it at 0, uses static addresses
	get a0, &ethernet_rx_frame
	get a1, $MAC_PEER_32_ADDRESS_TOP
	get a2, $MAC_PEER_16_ADDRESS_BOT
	get a3, $MAC_LOCAL_32_ADDRESS_TOP
	get a4, $MAC_LOCAL_16_ADDRESS_BOT
	get a5, $EXPERIMENT_ETHER_TYPE
//write ethernet frame
	bcall10 #write_ethernet_frame

	//set payload
	get a0, &ethernet_rx_frame + 14
	get a1, &message
	get a2, 12
	push rp
	blink21 #memcpy
	pop rp
	jret ac

//----------------------------------

//takes a0, (a1:32, a2:16), (a3:32, a4:16), a5:16, and writes into a buffer, 14 bytes
//returning the new ptr
//[mac1:48][mac2:48][type:16]

write_ethernet_frame:
	mv ac, a0
//first mac address
	st.32 a1, [ac, 0]
	st.16 a2, [ac, 4]
//sceond mac address
	st.32 a3, [ac, 6]
	st.16 a4, [ac, 10]
//type
	st.16 a5, [ac, 12]
//done
	addi ac, ac, 14
	jret a0





//------------------------------------------------------------------------------------------------------
//standard functions

//takes ptr in a0
print:
	get t0, $DISPLAY
print_basic_loop:
	ld+a.8 [a0+]
	sta.8 [t0]
	baneqz #print_basic_loop
	geta 0
	sta.8 [t0]
	jret ac

//----------------------------------
//takes ptr in a0
println:
	get t0, $DISPLAY
println_loop:
	ld+a.8 [a0+]
	sta.8 [t0]
	baneqz #println_loop
	geta 10
	sta.8 [t0]
	geta 0
	sta.8 [t0]
	jret ac

//----------------------------------


//----------------------------------
//takes int in a0
printhex_32:
	get t1, 28
	b #printhex_common
printhex_8:
	get t1, 4
	b #printhex_common
printhex_common:
	get t0, &hex_digits
	get t2, $DISPLAY
printhex_loop:
//shift the ac = a0 << t1
	srl ac, a0, t1
	andi ac, ac, 15

	add ac, t0, ac
	lda.8 [ac]
	sta.8 [t2]

	addi t1, t1, -4
	bge t1, z0, #printhex_loop

	jret ac


//write the
dumphex:
	add ac, a0, a1
	icx a0, ac
	obxeqc #dumphex_done
dumphex_loop:
	ld+a.8 [ix+]
	mv a0, ac
	bcall10 #printhex_8
	bxneqc #dumphex_loop
	jret ac

//----------------------------------
//memcpy a0 is
//takes a0, a1, a2
memcpy:
	add ac, a1, a2
	icx a1, ac
	bxeqc #memcpy_done
memcpy_loop:
	ld+a.8 [ix+]
	st+a.8 [a0+]
	bxneqc #memcpy_loop
memcpy_done:
	j rp

//------------------------------------------------------------------------------------------------------
//extra size
hex_digits:
	!db "0123456789ABCDEF"
//----------------------------------

%align 4
ethernet_tx_frame:
	!rb $FRAME_CAPACITY

%align 4
ethernet_rx_frame:
	!rb $FRAME_CAPACITY

//----------------------------------

message:
	!db "hello world"

