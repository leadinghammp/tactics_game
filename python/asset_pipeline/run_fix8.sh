set -e
export HF_HUB_OFFLINE=1
N=../graphics/new_character
G5="m_ragnar m_varek m_leif f_wilhelmina m_pip f_kaida"
G7="m_ragnar m_varek m_leif f_wilhelmina m_pip f_kaida m_darius"
G9="m_darius f_kaida"
for sd in 5 7 9; do
  case $sd in 5) K="$G5";; 7) K="$G7";; 9) K="$G9";; esac
  python portrait_frame.py gen2 $N/v7_raw $sd $(echo $K | tr ' ' ',') 0.93 > $N/gen_log30_$sd.txt 2>&1
  args=""; for k in $K; do args="$args $k:$N/v7_raw/${k}_$sd.png"; done
  python portrait_refine_batch.py $N/v7_ref_$sd 0.42 $args > $N/gen_log31_$sd.txt 2>&1
  mkdir -p $N/v7_fin_$sd
  echo $K | tr ' ' '\n' | xargs -P 5 -I{} python portrait_finish.py $N/v7_ref_$sd/{}.png $N/v7_fin_$sd/{} --lines 0.5 --size 144x120 > $N/gen_log32_$sd.txt 2>&1
done
echo ALLDONE > $N/gen_log32_done.txt
