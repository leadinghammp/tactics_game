set -e
export HF_HUB_OFFLINE=1
N=../graphics/new_character
SEEDS="31 32 33 34 35 36"
python portrait_frame.py gen2 $N/v11_raw 31,32,33,34,35,36 m_varek 0.93 > $N/gen_log70.txt 2>&1
args=""; for sd in $SEEDS; do args="$args m_varek:$N/v11_raw/m_varek_$sd.png:$sd"; done
for sd in $SEEDS; do
  python portrait_refine_batch.py $N/v11_ref_$sd 0.42 m_varek:$N/v11_raw/m_varek_$sd.png > $N/gen_log71_$sd.txt 2>&1
  mkdir -p $N/v11_fin_$sd
  python portrait_finish.py $N/v11_ref_$sd/m_varek.png $N/v11_fin_$sd/m_varek --lines 0.5 --size 144x120 > $N/gen_log72_$sd.txt 2>&1
done
