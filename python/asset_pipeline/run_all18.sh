set -e
export HF_HUB_OFFLINE=1
N=../graphics/new_character
KEYS="ilsa f_brisa f_maren f_soraya f_tamsin m_corin m_halden m_idris m_pip f_nerys f_ysolde f_kaida f_wilhelmina m_darius m_leif m_tobias m_ragnar m_varek"
python portrait_frame.py gen2 $N/v6_raw 3 $(echo $KEYS | tr ' ' ',') 0.93 > $N/gen_log22.txt 2>&1
args=""; for k in $KEYS; do args="$args $k:$N/v6_raw/${k}_3.png"; done
python portrait_refine_batch.py $N/v6_ref 0.42 $args > $N/gen_log23.txt 2>&1
mkdir -p $N/final6
echo $KEYS | tr ' ' '\n' | xargs -P 5 -I{} python portrait_finish.py $N/v6_ref/{}.png $N/final6/{} --lines 0.5 --size 144x120 > $N/gen_log24.txt 2>&1
echo ALLDONE >> $N/gen_log24.txt
