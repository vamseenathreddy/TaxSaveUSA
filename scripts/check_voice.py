"""Transcribe each scene and show it beside the script: check_voice.py QUEUE_DIR... (model: see content/anim/REFILL.md)"""
import glob, sys, json, numpy as np, soundfile as sf, sherpa_onnx
m=__import__('os').environ.get('ASR_DIR','/tmp/asr/sherpa-onnx-whisper-base.en')+'/base.en-'
r=sherpa_onnx.OfflineRecognizer.from_whisper(encoder=m+'encoder.int8.onnx',decoder=m+'decoder.int8.onnx',tokens=m+'tokens.txt',num_threads=2)
for d in sys.argv[1:]:
    spec=json.load(open(d+'/spec.json'))
    print('==',d.split('/')[-1])
    for i,s in enumerate(spec['scenes']):
        a,rate=sf.read(f'{d}/voice/{i}.wav',dtype='float32')
        st=r.create_stream(); st.accept_waveform(rate,a); r.decode_stream(st)
        print(i,'HEARD:',st.result.text.strip()); print('  TEXT :',s['say'])
