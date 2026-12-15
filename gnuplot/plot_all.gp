# plot_all.gp
# ---------------------------------------------------------------------------
# Membuat Gambar 1-4 pada paper dari berkas data di output/.
# Jalankan dari FOLDER UTAMA proyek:   gnuplot gnuplot/plot_all.gp
# (label legenda dibaca dari output/label_gnuplot.gp yang dibuat run_model.py)
# ---------------------------------------------------------------------------

load 'output/label_gnuplot.gp'

set terminal pngcairo enhanced size 1000,650 font 'DejaVu Sans,14'
set decimalsign ','
set grid lc rgb '#d9d9d9' lw 1
set border lw 1.2
set key top left box lc rgb '#bfbfbf' samplen 3 spacing 1.3
set tics nomirror
set lmargin 11
set bmargin 4.5
set autoscale xfix   # sumbu x pas pada rentang data

# warna garis konsisten dengan paper (ungu, hijau, biru muda)
set linetype 1 lc rgb '#9400d3' lw 3
set linetype 2 lc rgb '#009e60' lw 3
set linetype 3 lc rgb '#56b4e9' lw 3

# ---------------- Gambar 1: kecepatan semburan vs tekanan regulator ----------------
set output 'output/grafik/gambar1_kecepatan_vs_tekanan.png'
set xlabel 'Tekanan regulator ΔP (kPa)'
set ylabel 'Kecepatan semburan v (m/s)'
unset key
set autoscale xfix
set yrange [42:56]
plot 'output/data_v_vs_P.dat' using 1:2 with lines lt 1 notitle

# ---------------- Gambar 2: daya kalor vs diameter (tiga tekanan) ----------------
set output 'output/grafik/gambar2_daya_vs_diameter.png'
set xlabel 'Diameter injektor d (mm)'
set ylabel 'Daya kalor Q (kW)'
set key top left box
set yrange [1.2:2.8]
plot for [i=1:n_p] 'output/data_Q_vs_d.dat' using 1:(column(i+1)) with lines lt i \
     title value(sprintf('lab_p%d', i))

# ---------------- Gambar 3: daya kalor vs tekanan (tiga diameter) ----------------
set output 'output/grafik/gambar3_daya_vs_tekanan.png'
set xlabel 'Tekanan regulator ΔP (kPa)'
set ylabel 'Daya kalor Q (kW)'
set key top left box
set yrange [1.2:2.8]
plot for [i=1:n_d] 'output/data_Q_vs_P.dat' using 1:(column(i+1)) with lines lt i \
     title value(sprintf('lab_d%d', i))

# ---------------- Gambar 4: perbandingan kenaikan daya kalor ----------------
set output 'output/grafik/gambar4_perbandingan_kenaikan.png'
set xlabel ''
set ylabel 'Kenaikan daya kalor (%)'
unset key
set style fill solid 0.8 border lc rgb '#9400d3'
set boxwidth 0.4 relative
set yrange [0:90]
set xrange [-0.6:1.6]
set grid ytics
set xtics nomirror
plot 'output/data_kenaikan.dat' using 0:2:xtic(1) with boxes lc rgb '#b95ae0' notitle, \
     '' using 0:2:(gprintf('%.2f%%', $2)) with labels offset 0,1 notitle

unset output
