from PIL import Image

def create_hq_ico():
    try:
        img = Image.open('nuralemlogo.png')
        if img.mode != 'RGBA':
            img = img.convert('RGBA')
            
        sizes = [(16,16), (32,32), (48,48), (64,64), (128,128), (256,256)]
        img.save('nuralem.ico', format='ICO', sizes=sizes)
        print("✅ Жоғары сапалы (256x256) nuralem.ico жасалды!")
    except Exception as e:
        print("❌ Қате:", e)

if __name__ == '__main__':
    create_hq_ico()
