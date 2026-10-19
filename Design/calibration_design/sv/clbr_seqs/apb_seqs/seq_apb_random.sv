/* -------------------------------------------------------------------
 * File       : seq_apb_random.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify APB
 * Contains   :- seq_apb_random class definition
		           - new constructor	
			         - body method
 * ------------------------------------------------------------------- */

 `ifndef SEQ_APB_RANDOM
 `define SEQ_APB_RANDOM
class seq_apb_random extends clbr_apb_base_seq;
    `uvm_object_utils(seq_apb_random)
    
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
      repeat(trans_cnt)begin
        assert(std::randomize(rand_value));
        assert(std::randomize(rand_count));
        rg_idx=$urandom_range(0,rgs_q.size());
        rgs_q[rg_idx].write(ral_status,rand_value);
        rgs_q[rg_idx].read (ral_status,value);
      end
    endtask: body
    // -------------------------------------------------------------------

endclass: seq_apb_random
`endif //SEQ_APB_RANDOM