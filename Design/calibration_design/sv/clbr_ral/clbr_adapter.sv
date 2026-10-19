/* -------------------------------------------------------------------
 * Author     : Team A
 * Description: clbr_adapter to convert between reg bus operations and bus sequence items
 * Contains   :
 *   - Definition of clbr_adapter class
 *   - Constructor method to initialize the adapter
 *   - reg2bus method to convert a reg bus operation to a bus sequence item
 *   - bus2reg method to convert a bus sequence item to a reg bus operation
 * ------------------------------------------------------------------- */
 
`ifndef CLBR_ADAPTER
`define CLBR_ADAPTER
class clbr_adapter extends uvm_reg_adapter;
  `uvm_object_utils(clbr_adapter)
	
	clbr_apb_seq_item apb_item;  // apb item to be used in reg2bus and bus2reg functions
  
	// * Constructor method
	// -------------------------------------------------------------------
	function new(string name = "");
		super.new(name);
	endfunction: new
	// -------------------------------------------------------------------
  


	// * Convert a reg bus operation to a bus sequence item
	// -------------------------------------------------------------------
	virtual function uvm_sequence_item reg2bus(const ref uvm_reg_bus_op rw);
	  // `uvm_info("adapter","creating bus item",UVM_LOW)
		apb_item        = clbr_apb_seq_item::type_id::create("apb_item");
		apb_item.paddr  = rw.addr;
    apb_item.pwrite = (rw.kind == UVM_WRITE)? 1:0;
	  apb_item.pwdata = rw.data;
		$cast(reg2bus, apb_item);
		return reg2bus;
	endfunction: reg2bus
	// -------------------------------------------------------------------
  


	// * Convert a bus sequence item to a reg bus operation
	// -------------------------------------------------------------------
	virtual function void bus2reg(uvm_sequence_item bus_item, ref uvm_reg_bus_op rw);
		clbr_apb_seq_item apb_item;
		$cast(apb_item, bus_item);	
		rw.addr = apb_item.paddr;
    rw.kind = (apb_item.pwrite)? UVM_WRITE : UVM_READ;
		case(rw.kind)
			UVM_READ : rw.data = apb_item.prdata;
			UVM_WRITE: rw.data = apb_item.pwdata;
		endcase
	endfunction: bus2reg
	// -------------------------------------------------------------------
endclass: clbr_adapter
`endif // CLBR_ADAPTER


