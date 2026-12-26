`timescale 1ns/1ps

module tb;
    reg clk, reset, enable, d;
    wire q;
    reg [3:0] trace [1:5];
    reg rst_in, en_in, d_in, previous, expected;
    integer i, trace_errors, table_errors;

    bit_register dut (.clk(clk), .reset(reset), .enable(enable), .d(d), .q(q));

    // Leave time for the nonblocking assignment before sampling q.
    task tick;
        input r, e, data;
        begin
            reset = r;
            enable = e;
            d = data;
            #5 clk = 1;
            #5 clk = 0;
        end
    endtask

    initial begin
        clk = 0;
        trace_errors = 0;
        table_errors = 0;
        $readmemb("trace.mem", trace);
        for (i = 1; i <= 5; i = i + 1) begin
            {rst_in, en_in, d_in, expected} = trace[i];
            tick(rst_in, en_in, d_in);
            if (q !== expected) begin
                $display("cycle %0d expected %b got %b", i, expected, q);
                trace_errors = trace_errors + 1;
            end
        end

        // Assert reset between rising edges to check synchronous behavior.
        tick(0, 1, 1);
        reset = 1;
        #1;
        if (q !== 1'b1)
            $fatal(1, "q changed before the rising edge");
        tick(1, 1, 1);
        if (q !== 1'b0)
            $fatal(1, "reset failed at the rising edge");

        // Seed q with a real write before testing each transition.
        for (i = 0; i < 16; i = i + 1) begin
            {rst_in, en_in, d_in, previous} = i[3:0];
            tick(0, 1, previous);
            if (q !== previous)
                $fatal(1, "could not write previous state %b", previous);
            expected = rst_in ? 0 : (en_in ? d_in : previous);
            tick(rst_in, en_in, d_in);
            if (q !== expected) begin
                $display("row %04b expected %b got %b", i[3:0], expected, q);
                table_errors = table_errors + 1;
            end
        end

        $display("trace errors %0d, table errors %0d", trace_errors, table_errors);
        if (trace_errors + table_errors > 0)
            $fatal(1, "register failed");
        $finish;
    end
endmodule
