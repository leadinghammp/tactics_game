set -e
export HF_HUB_OFFLINE=1
N=../graphics/new_character
for sd in 51 52 53 54 55; do
  python portrait_frame.py gen2 $N/v13_raw $sd m_ragnar,m_varek 0.93 > $N/gen_log90_$sd.txt 2>&1
  python portrait_refine_batch.py $N/v13_ref_$sd 0.42 m_ragnar:$N/v13_raw/m_ragnar_$sd.png m_varek:$N/v13_raw/m_varek_$sd.png > $N/gen_log91_$sd.txt 2>&1
  mkdir -p $N/v13_fin_$sd
  for k in m_ragnar m_varek; do python portrait_finish.py $N/v13_ref_$sd/$k.png $N/v13_fin_$sd/$k --lines 0.5 --size 144x120 >> $N/gen_log92_$sd.txt 2>&1; done
done
