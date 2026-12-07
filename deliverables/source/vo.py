from kokoro_onnx import Kokoro
import soundfile as sf, numpy as np
K="/tmp/claude-0/s/245712416266/scratchpad/kv/x/"
k=Kokoro(K+"vrp_kokoro_model/kokoro-v1.0.int8.onnx",K+"vrp_kokoro_voices/voices-v1.0.bin")
L=[
"Il existe des adresses… qui ne ressemblent à aucune autre.",
"Dar Lala Fatma. Une maison arabesque, au cœur d'Alger.",
"Chaque jeudi soir, le milieu de semaine change de saveur.",
"Un chef qui signe chaque plat… avec le feu, et avec le cœur.",
"Un buffet différent, chaque semaine. Des tajines mijotés, des couleurs, des parfums…",
"et cette générosité qui ne se raconte pas. Elle se partage.",
"Le temps d'un dîner, offrez-vous une autre ambiance.",
"Puis laissez la soirée se prolonger, sur la terrasse, sous le ciel d'Alger.",
"Dar Lala Fatma. Le buffet du jeudi. Une adresse… pas comme les autres.",
]
for i,t in enumerate(L):
    s,sr=k.create(t,voice="ff_siwis",speed=0.88,lang="fr-fr")
    s=np.asarray(s,dtype=np.float32)
    # trim silence
    idx=np.where(np.abs(s)>0.01)[0]; s=s[max(0,idx[0]-240):idx[-1]+2400]
    sf.write(f"vo/{i}.wav",s,sr); print(i,round(len(s)/sr,2))
