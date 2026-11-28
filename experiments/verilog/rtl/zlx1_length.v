// First-parcel length, including reserved encodings whose length is defined.
module zlx1_length
(
    input wire [15:0] first,
    output reg [1:0] parcels
);
    always @*
    begin
        parcels = 2'd0;
        if (first[0] || (first[15:11] >= 5'd2 && first[15:11] <= 5'd8))
            parcels = 2'd1;
        else
            case (first[15:6])
                2, 3, 4, 5, 6, 7, 8, 9, 19, 21, 22,
                38, 39, 40, 41, 42, 43, 50, 56:
                    parcels = 2'd1;
                0, 1, 10, 12, 13, 14, 15, 16, 17, 18,
                23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34,
                35, 36, 37, 44, 45, 46, 47, 48, 49, 51, 52,
                53, 54, 55, 57, 58:
                    parcels = 2'd2;
                11: parcels = 2'd3;
                default: parcels = 2'd0;
            endcase
    end
endmodule
