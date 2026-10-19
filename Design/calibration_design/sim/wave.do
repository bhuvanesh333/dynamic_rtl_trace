onerror {resume}
quietly WaveActivateNextPane {} 0
add wave -noupdate /tb_top/top_i/pclk
add wave -noupdate /tb_top/top_i/prst_n
add wave -noupdate /tb_top/top_i/psel
add wave -noupdate /tb_top/top_i/penable
add wave -noupdate /tb_top/top_i/pwrite
add wave -noupdate /tb_top/top_i/paddr
add wave -noupdate /tb_top/top_i/pwdata
add wave -noupdate /tb_top/top_i/pstrb
add wave -noupdate /tb_top/top_i/pslverr
add wave -noupdate /tb_top/top_i/prdata
add wave -noupdate /tb_top/top_i/pready
add wave -noupdate /tb_top/top_i/udp_tx_data
add wave -noupdate /tb_top/top_i/udp_tx_valid
add wave -noupdate /tb_top/top_i/prbs_rx_data
add wave -noupdate /tb_top/top_i/prbs_rx_valid
add wave -noupdate /tb_top/top_i/prbs_tx_valid
add wave -noupdate /tb_top/top_i/prbs_tx_data
add wave -noupdate /tb_top/top_i/hw_fatal_set
add wave -noupdate /tb_top/top_i/sw_intr_active
add wave -noupdate /tb_top/top_i/hw_non_fatal_set
add wave -noupdate /tb_top/top_i/fatal_intr_active
add wave -noupdate /tb_top/top_i/non_fatal_intr_active
TreeUpdate [SetDefaultTree]
WaveRestoreCursors {{Cursor 1} {150 ns} 0}
quietly wave cursor active 1
configure wave -namecolwidth 150
configure wave -valuecolwidth 100
configure wave -justifyvalue left
configure wave -signalnamewidth 0
configure wave -snapdistance 10
configure wave -datasetprefix 0
configure wave -rowmargin 4
configure wave -childrowmargin 2
configure wave -gridoffset 0
configure wave -gridperiod 1
configure wave -griddelta 40
configure wave -timeline 0
configure wave -timelineunits ns
update
WaveRestoreZoom {0 ns} {716 ns}
