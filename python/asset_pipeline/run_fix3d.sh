set -e
export HF_HUB_OFFLINE=1
N=../graphics/new_character
K="m_ragnar m_varek f_kaida"
for sd in 21 22 23 24 25; do
  python portrait_frame.py gen2 $N/v10_raw $sd $(echo $K | tr ' ' ',') 0.90 > $N/gen_log60_$sd.txt 2>&1
  args=""; for k in $K; do args="$args $k:$N/v10_raw/${k}_$sd.png"; done
  python portrait_refine_batch.py $N/v10_ref_$sd 0.42 $args > $N/gen_log61_$sd.txt 2>&1
  mkdir -p $N/v10_fin_$sd
  echo $K | tr ' ' '\n' | xargs -P 3 -I{} python portrait_finish.py $N/v10_ref_$sd/{}.png $N/v10_fin_$sd/{} --lines 0.5 --size 144x120 > $N/gen_log62_$sd.txt 2>&1
done
