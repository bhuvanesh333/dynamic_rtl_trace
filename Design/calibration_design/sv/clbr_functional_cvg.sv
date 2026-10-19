`ifndef FN_COV
`define FN_COV
class clbr_functional_cvg extends uvm_component;
	`uvm_component_utils(clbr_functional_cvg);

	clbr_apb_sequence_item h_pkt;
	bit apb_invalid_addr;
	bit[4:0] udp_patter_sel;
	bit [1:0] udp_mode;
	bit [1:0] udp_event;
	bit [1:0] prbs_polynomial;
	covergroup apb_cg();
		//Address has to be changed for number of registers in the design
		apb_addr_cp: coverpoint h_pkt.paddr {
			bins addr_bin[16] = {[0:16'hffff]};
		}
		apb_data_cp: coverpoint h_pkt.pwdata {
			bins data_bin[32] = {[0:32'hffff]};
		}
		apb_access_cp: coverpoint h_pkt.pwrite {
			bins access_bin[2] = {0, 1};
		}
		apb_slverr_cp: coverpoint h_pkt.pslverr {
			bins slverr_bin[2] = {0, 1};
		}
		apb_invalid_addr_cp: coverpoint apb_invalid_addr {
			bins invalid_addr_bin[2] = {1};
		}
		apb_cross: cross apb_addr_cp, apb_data_cp, apb_access_cp {};
	endgroup: apb_cg

	covergroup udp_cg();
		//UDP enable coverage - pending

		udp_patter_sel_cp: coverpoint udp_patter_sel {
			bins pattern_sel_bin[5] = {[0:4]};
		}
		udp_mode_cp: coverpoint udp_mode {
			bins mode_bin[2] = {1,2};
		}
		udp_event_cp: coverpoint udp_event {
			bins event_bin[2] = {1,2};
		}
		udp_cross: cross udp_patter_sel_cp, udp_mode_cp, udp_event_cp {};
	endgroup: udp_cg

	covergroup prbs_cg();
		prbs_polynomial_cp: coverpoint prbs_polynomial {
			bins polynomial_bin[4] = {[0:3]};
		}
		prbs_tx_lane_cp: coverpoint prbs_tx_lane {
			bins tx_lane_bin[16] = {[0:15]};
		}
		prbs_rx_lane_cp: coverpoint prbs_rx_lane {
			bins rx_lane_bin[16] = {[0:15]};
		}
		//prbs_error_cp
		prbs_cross: cross prbs_polynomial_cp, prbs_tx_lane_cp, prbs_rx_lane_cp {};
	endgroup: prbs_cg

	covergroup intr_cg();
	endgroup: intr_cg

    // *  constructor method
	function new(string name, uvm_component parent);
		super.new(name, parent);
		apb_cg = new();
		udp_cg = new();
		prbs_cg = new();
		intr_cg = new();
	endfunction: new

	function void apb_sample(clbr_apb_sequence_item h_pkt);
		$cast(this.h_pkt, h_pkt);
		apb_cg.sample(h_pkt, apb_invalid_addr);
	endfunction: apb_sample

	function void udp_sample();
		udp_cg.sample(udp_patter_sel, udp_mode, udp_event);
	endfunction: udp_sample

	function void prbs_sample();
		prbs_cg.sample(prbs_polynomial, prbs_tx_lane, prbs_rx_lane);
	endfunction: prbs_sample	

	function void intr_sample();
		intr_cg.sample();
	endfunction: intr_sample
	
endclass: clbr_functional_cvg
`endif