set -e
export HF_HUB_OFFLINE=1
N=../graphics/new_character
K="m_varek m_darius"
for sd in 15 17 19; do
  python portrait_frame.py gen2 $N/v9_raw $sd $(echo $K | tr ' ' ',') 0.93 > $N/gen_log50_$sd.txt 2>&1
  args=""; for k in $K; do args="$args $k:$N/v9_raw/${k}_$sd.png"; done
  python portrait_refine_batch.py $N/v9_ref_$sd 0.42 $args > $N/gen_log51_$sd.txt 2>&1
  mkdir -p $N/v9_fin_$sd
  echo $K | tr ' ' '\n' | xargs -P 2 -I{} python portrait_finish.py $N/v9_ref_$sd/{}.png $N/v9_fin_$sd/{} --lines 0.5 --size 144x120 > $N/gen_log52_$sd.txt 2>&1
done
