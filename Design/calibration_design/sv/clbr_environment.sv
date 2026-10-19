`ifndef CLBR_ENVIROMENT
`define CLBR_ENVIROMENT
class clbr_environment extends uvm_env;
	`uvm_component_utils(clbr_environment)
  

	// * environment components
	// -------------------------------------------------------------------
	clbr_tb_config 		  top_cfg        ;
	clbr_apb_agent 	  	h_apb_agent    ;
	clbr_reset_agent   	h_rst_agent    ;
	clbr_udp_agent 		  h_udp_agent    ;
	clbr_intrp_agent   	h_intrp_agent  ;
	clbr_prbs_rx_agent 	h_prbs_rx_agent;
	clbr_prbs_tx_agent 	h_prbs_tx_agent;
	clbr_scoreboard   	h_scbd         ;
	clbr_adapter   	  	h_adapter      ;
	clbr_top_reg_block  h_reg_model    ;
	// -------------------------------------------------------------------
  

	// confogs to be shared 
	// -------------------------------------------------------------------
	clbr_apb_config       h_apb_cfg    ;
  clbr_udp_config       h_udp_cfg    ;
  clbr_reset_config     h_reset_cfg  ;
  clbr_intrp_config     h_intrp_cfg  ;
  clbr_prbs_rx_config   h_prbs_rx_cfg;
  clbr_prbs_tx_config   h_prbs_tx_cfg;
	// -------------------------------------------------------------------
	
	uvm_reg_predictor #(clbr_apb_seq_item) h_predictor;
	
	// constructor method
	// -------------------------------------------------------------------
	function new(string name, uvm_component parent);
		super.new(name, parent);
	endfunction: new
  // -------------------------------------------------------------------


	// build phase to create components and config objects
	// -------------------------------------------------------------------
	function void build_phase(uvm_phase phase);
		super.build_phase(phase);
		if(!uvm_config_db#(clbr_tb_config)::get(this, "", "clbr_tb_config", top_cfg)) 
			`uvm_fatal(get_type_name(), "TOP CONFIG NOT GET IN ENVIRONMENT")

		if(top_cfg.has_apb_agent) begin
			h_apb_agent = clbr_apb_agent::type_id::create("h_apb_agent", this);
			h_apb_agent.agent_type = UVM_ACTIVE;
		end

		if(top_cfg.has_reset_agent) begin
			h_rst_agent = clbr_reset_agent::type_id::create("h_rst_agent", this);
			h_rst_agent.agent_type = UVM_ACTIVE;
		end

		if(top_cfg.has_intrp_agent) begin
			h_intrp_agent = clbr_intrp_agent::type_id::create("h_intrp_agent", this);
			h_intrp_agent.agent_type = UVM_ACTIVE;
		end

		if(top_cfg.has_prbs_rx_agent) begin
			h_prbs_rx_agent = clbr_prbs_rx_agent::type_id::create("h_prbs_rx_agent", this);
			h_prbs_rx_agent.agent_type = UVM_ACTIVE;
		end

		if(top_cfg.has_prbs_tx_agent) begin
			h_prbs_tx_agent = clbr_prbs_tx_agent::type_id::create("h_prbs_tx_agent", this);
			h_prbs_tx_agent.agent_type = UVM_PASSIVE;
		end

		if(top_cfg.has_udp_agent) begin
			h_udp_agent = clbr_udp_agent::type_id::create("h_udp_agent", this);
			h_udp_agent.agent_type = UVM_PASSIVE;
		end

		if(top_cfg.has_scbd) 
			h_scbd = clbr_scoreboard::type_id::create("h_scbd", this);

		h_adapter   =       clbr_adapter::type_id::create("h_adapter");
		h_reg_model = clbr_top_reg_block::type_id::create("h_reg_model");
		h_predictor = uvm_reg_predictor#(clbr_apb_seq_item)::type_id::create("h_predictor", this);
		h_reg_model.build();
		set_config();
	endfunction: build_phase
	// -------------------------------------------------------------------
  

	
	// connect phase to connect components
	// -------------------------------------------------------------------
	function void connect_phase(uvm_phase phase);
		super.connect_phase(phase);

		h_reg_model.default_map.set_sequencer(h_apb_agent.h_apb_seqr, h_adapter);	
		h_predictor.map     = h_reg_model.default_map;	
		h_predictor.adapter = h_adapter;	
		h_apb_agent.h_apb_monitor.apb_mon_analysis_port.connect(h_predictor.bus_in);

		if(top_cfg.has_scbd) begin
			h_apb_agent        .h_apb_monitor    .apb_mon_analysis_port.connect (h_scbd.apb_mon_imp    );
			h_udp_agent        .h_udp_monitor    .udp_mon_analysis_port.connect (h_scbd.udp_mon_imp    );
			h_intrp_agent    .h_intrp_monitor  .intrp_mon_analysis_port.connect (h_scbd.intrp_mon_imp  );
			h_prbs_rx_agent.h_prbs_rx_monitor.prbs_rx_mon_analysis_port.connect (h_scbd.prbs_rx_mon_imp);
			h_prbs_tx_agent.h_prbs_tx_monitor.prbs_tx_mon_analysis_port.connect (h_scbd.prbs_tx_mon_imp);
			h_rst_agent        .h_rst_monitor    .rst_mon_analysis_port.connect (h_scbd.rst_mon_imp    );
		end
	endfunction: connect_phase
	// -------------------------------------------------------------------
  

	// method to set configs in config db for agents and scoreboard
	// -------------------------------------------------------------------
	function void set_config();
	  `uvm_info(get_type_name(), "inside environment set_config method", UVM_HIGH)
		uvm_config_db #(clbr_apb_config     ):: set  (this, "h_apb_agent*"    , "h_apb_cfg"     ,     h_apb_cfg);
   	uvm_config_db #(clbr_intrp_config   ):: set  (this, "h_intrp_agent*"  , "h_intrp_cfg"   ,   h_intrp_cfg);
    uvm_config_db #(clbr_prbs_rx_config ):: set  (this, "h_prbs_rx_agent*", "h_prbs_rx_cfg" , h_prbs_rx_cfg);
    uvm_config_db #(clbr_prbs_tx_config ):: set  (this, "h_prbs_tx_agent*", "h_prbs_tx_cfg" , h_prbs_tx_cfg);
    uvm_config_db #(clbr_reset_config   ):: set  (this, "h_reset_agent*"  , "h_reset_cfg"   ,   h_reset_cfg);
    uvm_config_db #(clbr_udp_config     ):: set  (this, "h_udp_agent*"    , "h_udp_cfg"     ,     h_udp_cfg);
		uvm_config_db #(clbr_top_reg_block  ):: set  (null, "*"               , "ral_model"     ,   h_reg_model);
  endfunction:  set_config
	// -------------------------------------------------------------------
endclass: clbr_environment

`endif // CLBR_ENVIROMENT


