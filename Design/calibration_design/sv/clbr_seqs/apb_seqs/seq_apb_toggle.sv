/* -------------------------------------------------------------------
 * File       : seq_apb_toggle.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify APB toggle test
 * Contains   : - seq_apb_toggle class definition
		        - new constructor	
			    - body method
 * ------------------------------------------------------------------- */

 `ifndef SEQ_APB_TOGGLE
 `define SEQ_APB_TOGGLE
class seq_apb_toggle extends clbr_apb_base_seq;
    `uvm_object_utils(seq_apb_toggle)
    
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
      foreach(rgs_q[i])begin
       `uvm_info(get_type_name(),$sformatf("register name = %0s",rgs_q[i].get_name()),UVM_LOW)
        if(rgs_q[i].get_name() != "udp_ctrl") begin
    
         rgs_q[i].write(ral_status,32'h00000000);
         void'(rgs_q[i].predict(32'h0));
         rgs_q[i].mirror(ral_status,UVM_CHECK);
         assert(ral_status == UVM_IS_OK);
       
         rgs_q[i].write(ral_status,32'h55555555);
         void'(rgs_q[i].predict(32'h55555555));
         rgs_q[i].mirror(ral_status,UVM_CHECK);
         assert(ral_status == UVM_IS_OK);
  
         rgs_q[i].write(ral_status,32'haaaaaaaa);
         void'(rgs_q[i].predict(32'haaaaaaaa));
         rgs_q[i].mirror(ral_status,UVM_CHECK);
         assert(ral_status == UVM_IS_OK);
       
         rgs_q[i].write(ral_status,32'hffffffff);
         void'(rgs_q[i].predict(32'h0));
         rgs_q[i].mirror(ral_status,UVM_CHECK);
         assert(ral_status == UVM_IS_OK);
       end
     end 
    endtask: body
    // -------------------------------------------------------------------

endclass: seq_apb_toggle
`endif //SEQ_APB_TOGGLE