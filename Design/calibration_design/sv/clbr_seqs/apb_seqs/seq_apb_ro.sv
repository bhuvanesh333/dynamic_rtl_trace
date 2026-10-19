/* -------------------------------------------------------------------
 * File       : seq_apb_ro.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify APB
 * Contains   : - seq_apb_ro class definition
		        - new constructor	
			    - body method
 * ------------------------------------------------------------------- */

 `ifndef SEQ_APB_RO
 `define SEQ_APB_RO
class seq_apb_ro extends clbr_apb_base_seq;
    
    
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

endclass: seq_apb_ro
`endif //SEQ_APB_RO