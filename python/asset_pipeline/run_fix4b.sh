set -e
export HF_HUB_OFFLINE=1
N=../graphics/new_character
K="m_ragnar m_varek m_darius f_kaida"
for sd in 11 13; do
  python portrait_frame.py gen2 $N/v8_raw $sd $(echo $K | tr ' ' ',') 0.93 > $N/gen_log40_$sd.txt 2>&1
  args=""; for k in $K; do args="$args $k:$N/v8_raw/${k}_$sd.png"; done
  python portrait_refine_batch.py $N/v8_ref_$sd 0.42 $args > $N/gen_log41_$sd.txt 2>&1
  mkdir -p $N/v8_fin_$sd
  echo $K | tr ' ' '\n' | xargs -P 4 -I{} python portrait_finish.py $N/v8_ref_$sd/{}.png $N/v8_fin_$sd/{} --lines 0.5 --size 144x120 > $N/gen_log42_$sd.txt 2>&1
done
