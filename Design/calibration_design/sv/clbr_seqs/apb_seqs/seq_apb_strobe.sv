/* -------------------------------------------------------------------
 * File       : seq_apb_strobe.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify APB
 * Contains   : - seq_apb_stobe class definition
		        - new constructor	
			    - body method
 * ------------------------------------------------------------------- */

 `ifndef SEQ_APB_STROBE
 `define SEQ_APB_STROBE
class seq_apb_strobe extends clbr_apb_base_seq;
    
    
    // constructor method
    // -------------------------------------------------------------------
    function new(string name = "");
        super.new(name);
    endfunction: new
    // -------------------------------------------------------------------



    // body method
    // -------------------------------------------------------------------
    task body();
    endtask: body
    // -------------------------------------------------------------------

endclass: seq_apb_strobe
`endif //SEQ_APB_STROBE