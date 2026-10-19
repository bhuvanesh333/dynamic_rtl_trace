/*
`define REG_UDP_P1                      ral_model.udp_reg_model.udp_pattern_1                  
`define REG_UDP_P2                      ral_model.udp_reg_model.udp_pattern_2                  
`define REG_UDP_P3                      ral_model.udp_reg_model.udp_pattern_3                  
`define REG_UDP_P4                      ral_model.udp_reg_model.udp_pattern_4                  
`define REG_UDP_P5                      ral_model.udp_reg_model.udp_pattern_5                  
`define REG_UDP_CTRL                    ral_model.udp_reg_model.udp_ctrl                      
`define REG_UDP_STATUS                  ral_model.udp_reg_model.udp_status                     
`define REG_UDP_TRANSMITTED_COUNT       ral_model.udp_reg_model.udp_transmitted_count          
`define REG_INTERRUPT_MASK_FATAL        ral_model.interrupt_reg_model.interrupt_mask_fatal     
`define REG_FATAL_INTERRUPT             ral_model.interrupt_reg_model.fatal_interrupt          
   
`define REG_INTERRUPT_MASK_NON_FATAL    ral_model.interrupt_reg_model.interrupt_mask_non_fatal 
`define REG_NON_FATAL_INTERRUPT         ral_model.interrupt_reg_model.non_fatal_interrupt      
`define REG_INTERRUPT_MASK_SW           ral_model.interrupt_reg_model.interrupt_mask_sw        
`define REG_SW_INTERRUPT                ral_model.interrupt_reg_model.sw_interrupt             
`define REG_SET_TX_PRBS_COUNT           ral_model.engine_reg_model.set_tx_prbs_count           
`define REG_TX_AND_RX_PRBS_ENABLE       ral_model.engine_reg_model.tx_and_rx_prbs_enable       
`define REG_RX_PRBS_RCV_COUNT           ral_model.engine_reg_model.rx_prbs_rcv_count               
`define REG_RX_PRBS_ERROR_COUNT         ral_model.engine_reg_model.rx_prbs_error_count         
`define REG_PRBS_TYPE                   ral_model.engine_reg_model.prbs_type                   

`define FLD_UDP_DONE                   `REG_UDP_STATUS.udp_done                          
`define FLD_UDP_OVERFLOW               `REG_UDP_STATUS.udp_overflow                     
`define FLD_UDP_TRANSMITTED_COUNT      `REG_UDP_TRANSMITTED_COUNT.udp_transmitted_count  
`define FLD_UDP_ENABLE                 `REG_UDP_CTRL.udp_enable
`define FLD_UDP_PATTERN_TYPE           `REG_UDP_CTRL.udp_pattern_type
`define FLD_UDP_CYC_TIME               `REG_UDP_CTRL.udp_cyc_time
`define FLD_NON_STOP_UDP               `REG_UDP_CTRL.non_stop_udp 
`define FLD_UDP_PATTERN_1              `REG_UDP_P1.udp_pattern
`define FLD_UDP_PATTERN_2              `REG_UDP_P2.udp_pattern
`define FLD_UDP_PATTERN_3              `REG_UDP_P3.udp_pattern
`define FLD_UDP_PATTERN_4              `REG_UDP_P4.udp_pattern
`define FLD_UDP_PATTERN_5              `REG_UDP_P5.udp_pattern

`define FLD_INTERRUPT_MASK_FATAL       `REG_INTERRUPT_MASK_FATAL.interrupt_mask_fatal 
`define FLD_FATAL_INTERRUPT            `REG_FATAL_INTERRUPT.fatal_interrupt
`define FLD_INTERRUPT_MASK_NON_FATAL   `REG_INTERRUPT_MASK_NON_FATAL.interrupt_mask_non_fatal
`define FLD_NON_FATAL_INTERRUPT        `REG_NON_FATAL_INTERRUPT.non_fatal_interrupt
`define FLD_INTERRUPT_MASK_SW          `REG_INTERRUPT_MASK_SW.interrupt_mask_sw
`define FLD_SW_INTERRUPT               `REG_SW_INTERRUPT.sw_interrupt
`define FLD_SET_TX_PRBS_COUNT          `REG_SET_TX_PRBS_COUNT.set_tx_prbs_count 
`define FLD_RX_PRBS_ENABLE             `REG_TX_AND_RX_PRBS_ENABLE.rx_prbs_enable
`define FLD_TX_PRBS_ENABLE             `REG_TX_AND_RX_PRBS_ENABLE.tx_prbs_enable
`define FLD_RX_PRBS_RCV_COUNT          `REG_RX_PRBS_RCV_COUNT.rx_prbs_rcv_count
`define FLD_RX_PRBS_ERROR_COUNT        `REG_RX_PRBS_ERROR_COUNT.rx_prbs_error_count
`define FLD_PRBS_SEL                   `REG_PRBS_TYPE.prbs_sel
`define FLD_PRBS_CFG                   `REG_PRBS_TYPE.prbs_cfg */

`ifndef CLBR_REG_DEF
`define CLBR_REG_DEF

`define REG_UDP_P1                      ral_model.udp_reg_model.udp_pattern_1                  
`define REG_UDP_P2                      ral_model.udp_reg_model.udp_pattern_2                  
`define REG_UDP_P3                      ral_model.udp_reg_model.udp_pattern_3                  
`define REG_UDP_P4                      ral_model.udp_reg_model.udp_pattern_4                  
`define REG_UDP_P5                      ral_model.udp_reg_model.udp_pattern_5                  
`define REG_UDP_CTRL                    ral_model.udp_reg_model.udp_ctrl                      
`define REG_UDP_STATUS                  ral_model.udp_reg_model.udp_status                     
`define REG_UDP_TRANSMITTED_COUNT       ral_model.udp_reg_model.udp_transmitted_count          
`define REG_INTERRUPT_MASK_FATAL        ral_model.interrupt_reg_model.interrupt_mask_fatal     
`define REG_FATAL_INTERRUPT             ral_model.interrupt_reg_model.fatal_interrupt          
   
`define REG_INTERRUPT_MASK_NON_FATAL    ral_model.interrupt_reg_model.interrupt_mask_non_fatal 
`define REG_NON_FATAL_INTERRUPT         ral_model.interrupt_reg_model.non_fatal_interrupt      
`define REG_INTERRUPT_MASK_SW           ral_model.interrupt_reg_model.interrupt_mask_sw        
`define REG_SW_INTERRUPT                ral_model.interrupt_reg_model.sw_interrupt             
`define REG_SET_TX_PRBS_COUNT           ral_model.engine_reg_model.set_tx_prbs_count           
`define REG_TX_AND_RX_PRBS_ENABLE       ral_model.engine_reg_model.tx_and_rx_prbs_enable       
`define REG_RX_PRBS_RCV_COUNT           ral_model.engine_reg_model.rx_prbs_rcv_count               
`define REG_RX_PRBS_ERROR_COUNT         ral_model.engine_reg_model.rx_prbs_error_count         
`define REG_PRBS_TYPE                   ral_model.engine_reg_model.prbs_type                   

`define FLD_UDP_DONE                   `REG_UDP_STATUS.udp_done                          
`define FLD_UDP_OVERFLOW               `REG_UDP_STATUS.udp_overflow                     
`define FLD_UDP_TRANSMITTED_COUNT      `REG_UDP_TRANSMITTED_COUNT.udp_transmitted_count  
`define FLD_UDP_ENABLE                 `REG_UDP_CTRL.udp_enable
`define FLD_UDP_PATTERN_TYPE           `REG_UDP_CTRL.udp_pattern_type
`define FLD_UDP_CYC_TIME               `REG_UDP_CTRL.udp_cyc_time
`define FLD_NON_STOP_UDP               `REG_UDP_CTRL.non_stop_udp 
`define FLD_UDP_PATTERN_1              `REG_UDP_P1.udp_pattern
`define FLD_UDP_PATTERN_2              `REG_UDP_P2.udp_pattern
`define FLD_UDP_PATTERN_3              `REG_UDP_P3.udp_pattern
`define FLD_UDP_PATTERN_4              `REG_UDP_P4.udp_pattern
`define FLD_UDP_PATTERN_5              `REG_UDP_P5.udp_pattern

`define FLD_INTERRUPT_MASK_FATAL       `REG_INTERRUPT_MASK_FATAL.interrupt_mask_fatal 
`define FLD_FATAL_INTERRUPT            `REG_FATAL_INTERRUPT.fatal_interrupt
`define FLD_INTERRUPT_MASK_NON_FATAL   `REG_INTERRUPT_MASK_NON_FATAL.interrupt_mask_non_fatal
`define FLD_NON_FATAL_INTERRUPT        `REG_NON_FATAL_INTERRUPT.non_fatal_interrupt
`define FLD_INTERRUPT_MASK_SW          `REG_INTERRUPT_MASK_SW.interrupt_mask_sw
`define FLD_SW_INTERRUPT               `REG_SW_INTERRUPT.sw_interrupt
`define FLD_SET_TX_PRBS_COUNT          `REG_SET_TX_PRBS_COUNT.set_tx_prbs_count 
`define FLD_RX_PRBS_ENABLE             `REG_TX_AND_RX_PRBS_ENABLE.rx_prbs_enable
`define FLD_TX_PRBS_ENABLE             `REG_TX_AND_RX_PRBS_ENABLE.tx_prbs_enable
`define FLD_RX_PRBS_RCV_COUNT          `REG_RX_PRBS_RCV_COUNT.rx_prbs_rcv_count
`define FLD_RX_PRBS_ERROR_COUNT        `REG_RX_PRBS_ERROR_COUNT.rx_prbs_error_count
`define FLD_PRBS_SEL                   `REG_PRBS_TYPE.prbs_sel
`define FLD_PRBS_CFG                   `REG_PRBS_TYPE.prbs_cfg
`endif
