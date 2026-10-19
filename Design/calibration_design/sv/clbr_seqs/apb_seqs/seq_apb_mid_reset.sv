/* -------------------------------------------------------------------
 * File       : seq_apb_mid_reset.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify APB
 * Contains   :- seq_apb_mid_reset class definition
		       - new constructor	
			   - body method
 * ------------------------------------------------------------------- */

 `ifndef SEQ_APB_MID_RESET
 `define SEQ_APB_MID_RESET
class seq_apb_mid_reset extends clbr_apb_base_seq;
    
    
    // constructor method
    // -------------------------------------------------------------------
    function new(string name = "");
        super.new(name);
    endfunction: new
    // -------------------------------------------------------------------



    // body method
    // -------------------------------------------------------------------
    task body();
      ral_model.get_registers(rgs_q);
      rg_idx = 0;
        // write to registers before reset
        foreach (rgs_q[i]) begin
            rgs_q[i].write(ral_status, i); // Write index as value for simplicity
        end
    endtask: body
    // -------------------------------------------------------------------

endclass: seq_apb_mid_reset
`endif //SEQ_APB_MID_RESET