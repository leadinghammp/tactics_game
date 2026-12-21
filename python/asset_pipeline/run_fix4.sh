set -e
export HF_HUB_OFFLINE=1
N=../graphics/new_character
python portrait_frame.py gen2 $N/v6b_raw 5,7 ilsa,m_corin,m_darius,m_idris 0.93 > $N/gen_log25.txt 2>&1
for sd in 5 7; do
  args=""; for k in ilsa m_corin m_darius m_idris; do args="$args $k:$N/v6b_raw/${k}_$sd.png"; done
  python portrait_refine_batch.py $N/v6b_ref_$sd 0.42 $args > $N/gen_log26_$sd.txt 2>&1
  mkdir -p $N/v6b_fin_$sd
  echo ilsa m_corin m_darius m_idris | tr ' ' '\n' | xargs -P 4 -I{} python portrait_finish.py $N/v6b_ref_$sd/{}.png $N/v6b_fin_$sd/{} --lines 0.5 --size 144x120 > $N/gen_log27_$sd.txt 2>&1
done
echo ALLDONE >> $N/gen_log27_7.txt
