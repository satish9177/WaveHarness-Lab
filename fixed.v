`timescale 1ns/1ps

module bit_register (
    input wire clk, reset, enable, d,
    output reg q
);
    always @(posedge clk) begin
        if (reset)
            q <= 1'b0;
        else if (enable)
            q <= d;
    end
endmodule
