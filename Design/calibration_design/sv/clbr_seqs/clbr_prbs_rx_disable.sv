/* -------------------------------------------------------------------
 * File       : clbr_prbs_rx_disable.sv
 * Author     : Team A
 * Description: apb sequence for generating scenarios to verify PRBS
 * ------------------------------------------------------------------- */

 `ifndef CLBR_PRBS_RX_DISABLE
 `define CLBR_PRBS_RX_DISABLE
class clbr_prbs_rx_disable extends clbr_apb_base_seq;
    `uvm_object_utils(clbr_prbs_rx_disable)
    
    // constructor method
    // -------------------------------------------------------------------
    function new(string name = "");
        super.new(name);
    endfunction: new
    // -------------------------------------------------------------------



    // body method
    // -------------------------------------------------------------------
    task body();
        // Disable PRBS RX
        `FLD_RX_PRBS_ENABLE.set(0);
        `REG_TX_AND_RX_PRBS_ENABLE.update(ral_status);
    endtask: body
    // -------------------------------------------------------------------

endclass: clbr_prbs_rx_disable
`endif //CLBR_PRBS_RX_DISABLE