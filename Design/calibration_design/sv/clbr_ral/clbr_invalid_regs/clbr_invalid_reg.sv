/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_invalid_reg to model an invalid register for testing error handling
 * Contains   :
 *   - Definition of clbr_invalid_reg class which extends uvm_reg
 *   - Constructor method to initialize the invalid register
  *   - Build method to create a dummy field for the invalid register
 * ------------------------------------------------------------------- */

`ifndef CLBR_INVALID_REG
`define CLBR_INVALID_REG

class clbr_invalid_reg extends uvm_reg;

   `uvm_object_utils(clbr_invalid_reg)

   
   // -------------------------------------------------------------------
   function new(string name = "clbr_invalid_reg");
      super.new(name, 32, UVM_NO_COVERAGE);
   endfunction: new
   // -------------------------------------------------------------------

// -------------------------------------------------------------------
   virtual function void build();
      // create dummy 32-bit field
      uvm_reg_field fld;

      fld = uvm_reg_field::type_id::create("dummy_fld");

      fld.configure(
         .parent(this),
         .size(32),
         .lsb_pos(0),
         .access("RW"),
         .volatile(0),
         .reset(0),
         .has_reset(1),
         .is_rand(0),
         .individually_accessible(1)
      );
   endfunction: build

endclass: clbr_invalid_reg
`endif // CLBR_INVALID_REG
