set -e
export HF_HUB_OFFLINE=1
N=../graphics/new_character
python portrait_frame.py gen2 $N/v12_raw 41,42,43,44 m_idris 0.93 > $N/gen_log80.txt 2>&1
for sd in 41 42 43 44; do
  python portrait_refine_batch.py $N/v12_ref_$sd 0.42 m_idris:$N/v12_raw/m_idris_$sd.png > $N/gen_log81_$sd.txt 2>&1
  mkdir -p $N/v12_fin_$sd
  python portrait_finish.py $N/v12_ref_$sd/m_idris.png $N/v12_fin_$sd/m_idris --lines 0.5 --size 144x120 > $N/gen_log82_$sd.txt 2>&1
done
