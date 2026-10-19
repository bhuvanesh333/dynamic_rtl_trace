/* -------------------------------------------------------------------
 * File       : seq_apb_basic_rw.sv
 * Author     : Team A
 * Description: apb sequence to verify register integrity by writing to each register and 
                verifying other registers are not changed
 * Contains   :- seq_apb_basic_rw class definition
		           - new constructor	
			         - body method to write to each registers and verify other registeres are not changed
 * ------------------------------------------------------------------- */

 `ifndef SEQ_APB_BASIC_RW
 `define SEQ_APB_BASIC_RW
class seq_apb_basic_rw extends clbr_apb_base_seq;
  `uvm_object_utils(seq_apb_basic_rw)
    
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
     ral_model.mirror(ral_status, UVM_CHECK);

     foreach(rgs_q[i]) begin
        rgs_q[i].write(ral_status, i);  
        ral_model.mirror(ral_status, UVM_CHECK);
        assert(ral_status == UVM_IS_OK);
     end
  endtask: body
  // -------------------------------------------------------------------

endclass: seq_apb_basic_rw
`endif //SEQ_APB_BASIC_RW