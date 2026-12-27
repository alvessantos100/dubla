# Créditos e licenças de terceiros

A [licença MIT do Dubla](LICENSE) cobre o código próprio. O instalador baixa os modelos separadamente, nas revisões indicadas em [download_models.py](download_models.py). Os pesos e os executáveis das dependências ficam fora do repositório.

## Modelos

- [Whisper small.en](https://huggingface.co/Systran/faster-whisper-small.en), da OpenAI, convertido pela SYSTRAN para CTranslate2. [Licença MIT](https://github.com/openai/whisper/blob/main/LICENSE).
- [OPUS-MT TC Big en-pt](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-pt), Helsinki-NLP, projeto OPUS-MT de Jörg Tiedemann e Santhosh Thottingal. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). O instalador converte o modelo para CTranslate2 com quantização INT8. Para português brasileiro, o Dubla usa o marcador `>>pob<<`.
- [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M), de hexgrad, sob Apache 2.0. O Dubla usa a [conversão ONNX da ONNX Community](https://huggingface.co/onnx-community/Kokoro-82M-v1.0-ONNX) com as vozes Dora, Alex e Santa.

## Ferramentas e interface

O processamento utiliza [FFmpeg](https://ffmpeg.org/), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [CTranslate2](https://github.com/OpenNMT/CTranslate2), [SentencePiece](https://github.com/google/sentencepiece), [ONNX Runtime](https://onnxruntime.ai/), [Misaki](https://github.com/hexgrad/misaki) e [eSpeak NG](https://github.com/espeak-ng/espeak-ng). A importação usa [yt-dlp](https://github.com/yt-dlp/yt-dlp) e [Deno](https://deno.com/).

A interface usa [Lucide](https://lucide.dev/), [Inter](https://rsms.me/inter/) e [Manrope](https://github.com/sharanda/manrope). Google e YouTube são marcas dos respectivos titulares. As dependências instaladas estão listadas em [requirements.txt](requirements.txt), [web/package-lock.json](web/package-lock.json) e [tools/package-lock.json](tools/package-lock.json).

## shadcn/ui

Os componentes em [web/src/components/ui](web/src/components/ui) são derivados do [shadcn/ui](https://github.com/shadcn-ui/ui). O aviso de licença original segue abaixo.

```text
MIT License

Copyright (c) 2023 shadcn

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

```
