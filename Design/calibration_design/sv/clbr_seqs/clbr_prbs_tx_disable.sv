/* -------------------------------------------------------------------
 * File       : clbr_prbs_tx_disable.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify PRBS
 * ------------------------------------------------------------------- */

 `ifndef CLBR_PRBS_TX_DISABLE
 `define CLBR_PRBS_TX_DISABLE
class clbr_prbs_tx_disable extends clbr_apb_base_seq;
    `uvm_object_utils(clbr_prbs_tx_disable)
    
    // constructor method
    // -------------------------------------------------------------------
    function new(string name = "");
        super.new(name);
    endfunction: new
    // -------------------------------------------------------------------



    // body method
    // -------------------------------------------------------------------
    task body();
        // Disable PRBS TX
        `FLD_SET_TX_PRBS_COUNT.set(0);
        `REG_SET_TX_PRBS_COUNT.update(ral_status);
        `FLD_TX_PRBS_ENABLE.set(0);
        `REG_TX_AND_RX_PRBS_ENABLE.update(ral_status);
    endtask: body
    // -------------------------------------------------------------------

endclass: clbr_prbs_tx_disable
`endif //CLBR_PRBS_TX_DISABLE