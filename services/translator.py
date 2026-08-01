import os
import re
from deep_translator import GoogleTranslator

class Translator:
    def __init__(self):
        pass

    def translate_srt(self, srt_content: str, source_lang: str, target_lang: str) -> dict:
        try:
            translator = GoogleTranslator(source=source_lang, target=target_lang)
            
            # Simple SRT parser
            blocks = srt_content.strip().split('\n\n')
            translated_blocks = []
            
            for block in blocks:
                lines = block.split('\n')
                if len(lines) >= 3:
                    idx = lines[0]
                    timestamp = lines[1]
                    text = ' '.join(lines[2:])
                    
                    try:
                        translated_text = translator.translate(text)
                    except:
                        translated_text = text # Fallback to original
                        
                    translated_blocks.append(f"{idx}\n{timestamp}\n{translated_text}")
                    
            translated_srt = '\n\n'.join(translated_blocks)
            return {"status": "success", "translated_srt": translated_srt}
        except Exception as e:
            return {"status": "error", "message": str(e)}

    def translate_file(self, srt_path: str, source_lang: str, target_lang: str) -> dict:
        if not os.path.exists(srt_path):
            return {"status": "error", "message": "SRT file not found"}
            
        try:
            with open(srt_path, 'r', encoding='utf-8') as f:
                content = f.read()
                
            res = self.translate_srt(content, source_lang, target_lang)
            if res['status'] == 'success':
                out_path = srt_path.replace('.srt', f'_{target_lang}.srt')
                with open(out_path, 'w', encoding='utf-8') as f:
                    f.write(res['translated_srt'])
                res['srt_path'] = out_path
                
            return res
        except Exception as e:
            return {"status": "error", "message": str(e)}
