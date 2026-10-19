`ifndef CLBR_SCOREBOARD
`define CLBR_SCOREBOARD
class clbr_scoreboard extends uvm_scoreboard;
	`uvm_component_utils(clbr_scoreboard)
  
  // ports for receiving transactions from monitors
	// -------------------------------------------------------------------
	`uvm_analysis_imp_decl (_apb_mon)
	`uvm_analysis_imp_decl (_udp_mon)
	`uvm_analysis_imp_decl (_intrp_mon)
	`uvm_analysis_imp_decl (_prbs_rx_mon)
	`uvm_analysis_imp_decl (_prbs_tx_mon)
	`uvm_analysis_imp_decl (_rst_mon)
	// -------------------------------------------------------------------
  
	// prbs reeference model
	clbr_ref_model prbs_model;


  //local variables declarations
  bit[2:0]  udp_pattern_type;
  bit[31:0] udp_pattern_value [bit[2:0]];
  bit[2:0] reset_count;

	int tx_init_skip_cnt;
  // -------------------------------------------------------------------

  // prbs_ref_model prbs_model;

  // porst instantiations
	// -------------------------------------------------------------------------------------
	uvm_analysis_imp_apb_mon     #(clbr_apb_seq_item,     clbr_scoreboard) apb_mon_imp    ;
	uvm_analysis_imp_udp_mon     #(clbr_udp_seq_item,     clbr_scoreboard) udp_mon_imp    ;
	uvm_analysis_imp_intrp_mon   #(clbr_intrp_seq_item,   clbr_scoreboard) intrp_mon_imp  ;
	uvm_analysis_imp_prbs_rx_mon #(clbr_prbs_rx_seq_item, clbr_scoreboard) prbs_rx_mon_imp;
	uvm_analysis_imp_prbs_tx_mon #(clbr_prbs_tx_seq_item, clbr_scoreboard) prbs_tx_mon_imp;
	uvm_analysis_imp_rst_mon     #(clbr_reset_seq_item,   clbr_scoreboard) rst_mon_imp    ;
	// -------------------------------------------------------------------------------------



  // constructor method
	// -------------------------------------------------------------------
	function new(string name, uvm_component parent);
    super.new(name, parent);
		prbs_model = new();
  endfunction: new
	// -------------------------------------------------------------------

  // -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
		super.build_phase(phase);
		apb_mon_imp     = new  ("apb_mon_imp",     this);
		udp_mon_imp     = new  ("udp_mon_imp",     this);
		intrp_mon_imp   = new  ("intrp_mon_imp",   this);
		prbs_rx_mon_imp = new  ("prbs_rx_mon_imp", this);
		prbs_tx_mon_imp = new  ("prbs_tx_mon_imp", this);
		rst_mon_imp     = new  ("rst_mon_imp",     this);
	endfunction: build_phase
	// -------------------------------------------------------------------
  
	// write rst mon 
	// -------------------------------------------------------------------
	function void write_rst_mon(clbr_reset_seq_item h_pkt);
	  reset_count++;
	  prbs_model.reset();
	endfunction: write_rst_mon
	// -------------------------------------------------------------------
  

	// write apb mon
	// -------------------------------------------------------------------
	function void write_apb_mon(clbr_apb_seq_item h_pkt);
	 	if(h_pkt.pwrite == 1) begin
			case(h_pkt.paddr)
				16'h1000: udp_pattern_type     = h_pkt.pwdata[3:1];
				16'h1004: udp_pattern_value[1] = h_pkt.pwdata;
				16'h1008: udp_pattern_value[2] = h_pkt.pwdata;
				16'h100c: udp_pattern_value[3] = h_pkt.pwdata;
				16'h1010: udp_pattern_value[4] = h_pkt.pwdata;
				16'h1014: udp_pattern_value[5] = h_pkt.pwdata;
			endcase
		end
	endfunction: write_apb_mon
	// -------------------------------------------------------------------


  // write udp mon
	// -------------------------------------------------------------------
	function void write_udp_mon(clbr_udp_seq_item h_pkt);
		`uvm_info(get_type_name(), $sformatf("UDP packet received: %s", h_pkt.sprint()), UVM_LOW);
		case(udp_pattern_type)
			0: check_udp_value(h_pkt, udp_pattern_value[1]);
			1: check_udp_value(h_pkt, udp_pattern_value[2]);
			2: check_udp_value(h_pkt, udp_pattern_value[3]);
			3: check_udp_value(h_pkt, udp_pattern_value[4]);
			4: check_udp_value(h_pkt, udp_pattern_value[5]);
		endcase
	endfunction: write_udp_mon
	// -------------------------------------------------------------------
	

	// write prbs rx mon
	// -------------------------------------------------------------------
	function void write_prbs_rx_mon(clbr_prbs_rx_seq_item h_pkt);
	  if(h_pkt.prbs_rx_valid) begin
			bit [31:0] exp_data;
			prbs_model.step_rx(h_pkt.prbs_rx_data, exp_data);
			if(h_pkt.prbs_rx_data !== exp_data) begin
				`uvm_error("PRBS_RX_MISMATCH", $sformatf("Received PRBS RX data: %h does not match expected value: %h", h_pkt.prbs_rx_data, exp_data))
			end
			else begin
				`uvm_info("PRBS_RX_MATCH", $sformatf("Received PRBS RX data: %h matches expected value: %h", h_pkt.prbs_rx_data, exp_data), UVM_LOW)
			end
		end
		// else begin
		// 	prbs_model.step_rx();
		// end
	endfunction: write_prbs_rx_mon
	// -------------------------------------------------------------------
  


	// write write prbs rx mon
	// -------------------------------------------------------------------
	function void write_prbs_tx_mon(clbr_prbs_tx_seq_item h_pkt);
	  clbr_prbs_tx_seq_item cl_pkt;
		tx_init_skip_cnt ++;
		if(tx_init_skip_cnt <= 3) begin
			`uvm_info(get_type_name(), $sformatf("Skipping PRBS TX data check for initial packet %0d", tx_init_skip_cnt), UVM_LOW);
			return;
		end
		$cast(cl_pkt, h_pkt.clone());
	if(reset_count >= 1) begin
	  if(cl_pkt.prbs_tx_valid) begin
			bit [31:0] exp_data;
			prbs_model.step_tx(exp_data);
			if(cl_pkt.prbs_tx_data !== exp_data) begin
				`uvm_error("PRBS_TX_MISMATCH", $sformatf("Received PRBS TX data: %h does not match expected value: %h", cl_pkt.prbs_tx_data, exp_data))
			end
			else begin
				`uvm_info("PRBS_TX_MATCH", $sformatf("Received PRBS TX data: %h matches expected value: %h", cl_pkt.prbs_tx_data, exp_data), UVM_LOW)
			end
		end
	end
	endfunction: write_prbs_tx_mon
	// -------------------------------------------------------------------


  // write intrp mon
	// -------------------------------------------------------------------
	function void write_intrp_mon(clbr_intrp_seq_item h_pkt);
	endfunction: write_intrp_mon
	// -------------------------------------------------------------------
  
	// UDP checker
	// -------------------------------------------------------------------
	function void check_udp_value(clbr_udp_seq_item h_pkt, bit[31:0] expected_value);
		if(h_pkt.udp_tx_data != expected_value) begin
			`uvm_error("UDP_MISMATCH", $sformatf("Received UDP data: %h does not match expected value: %h", h_pkt.udp_tx_data, expected_value))
		end
		else begin
			`uvm_info("UDP_MATCH", $sformatf("Received UDP data: %h matches expected value: %h", h_pkt.udp_tx_data, expected_value), UVM_LOW)
		end	
	endfunction: check_udp_value 
	// -------------------------------------------------------------------
	
endclass: clbr_scoreboard
`endif //CLBR_SCOREBOARD

