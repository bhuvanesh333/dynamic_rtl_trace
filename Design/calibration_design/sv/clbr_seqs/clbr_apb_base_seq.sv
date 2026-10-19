/* -------------------------------------------------------------------
 * File       : clbr_apb_base_seq.sv
 * Author     : Team A
 * Description: apb base sequence for generating scenarios to verify APB
 * Contains   :
 * ------------------------------------------------------------------- */

 `ifndef CLBR_APB_BASE_SEQ
 `define CLBR_APB_BASE_SEQ
class clbr_apb_base_seq extends uvm_sequence#(clbr_apb_seq_item);
    `uvm_object_utils(clbr_apb_base_seq)
    //`uvm_declare_p_sequencer(clbr_virtual_seqr)
    
    //regmodel
    clbr_top_reg_block ral_model;
    
    // config variables
    int rd_cnt    ;
    int wr_cnt    ;
    bit is_rand   ;
    int trans_cnt ;
    bit addr_invld;
    
    // register queue
    uvm_reg rgs_q[$];
    int     rg_idx;

    // randomization variables
    int rand_value;
    int rand_count;

    // stats variables
    uvm_status_e ral_status;
    int value;


    // constructor method
    // -------------------------------------------------------------------
    function new(string name = "");
        super.new(name);
        if(!uvm_config_db#(clbr_top_reg_block)::get(null,"","ral_model",ral_model))
      `uvm_fatal(get_type_name(),"unable to acquire ral model from config db")
    endfunction: new
    // -------------------------------------------------------------------
    

    // pre body method
    // -------------------------------------------------------------------
    task     pre_body();
    
    endtask: pre_body
    // -------------------------------------------------------------------


    // body method
    // -------------------------------------------------------------------
    virtual task body();
      ral_model.get_registers(rgs_q);
      foreach(rgs_q[i]) begin
        rgs_q[i].write(ral_status, i); // Write a unique value to each register
      end
      foreach(rgs_q[i]) begin
        rgs_q[i].read(ral_status, value);
      end
    endtask: body
    // -------------------------------------------------------------------
    
endclass: clbr_apb_base_seq
`endif //CLBR_APB_BASE_SEQ