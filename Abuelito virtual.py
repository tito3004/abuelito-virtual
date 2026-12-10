import pywhatkit, wikipedia, keyboard, pyttsx3, os
import speech_recognition as sr
import subprocess as sub
sites={
                    'Google':'google.com',
                    'google':'google.com',
                    'Gmail':'gmail.com',
                    'gmail':'gmail.com',
                    'YouTube':'youtube.com',
                    'youTube':'youtube.com',
                    'Facebook':'facebook.com',
                    'facebook':'facebook.com',
                    'WhatsApp':'web.whatsapp.com',
                    'correo':'outlook.com',
                    'Correo':'outlook.com',
                    'whatsApp':'web.whatsapp.com',
                    'Twitter':'twitter.com',
                    'twitter':'twitter.com',
                    'Instagram':'instragram.com',
                    'instagram':'instragram.com'
               }
progamas={
                    'Fotos':'Microsoft.Photos.exe',
                    'fotos':'Microsoft.Photos.exe',
                    'Word': 'WINWORD.exe',
                    'word': 'WINWORD.exe',
                    'Excel':'EXCEL.EXE',
                    'excel':'EXCEL.EXE',
                    'Powerpoint':'POWERPNT.EXE',
                    'Power Point':'POWERPNT.EXE',
                    'powerpoint':'POWERPNT.EXE',
                    'correo':'HxOutlook.exe',
                    'Correo':'HxOutlook.exe',
                    'Outlook':'OUTLOOK.EXE',
                    'outlook':'OUTLOOK.EXE',
                    'Chrome' : 'chrome.exe',
                    'chrome' : 'chrome.exe',
                    'navegador' : 'chrome.exe',
                    'Navegador' : 'chrome.exe',
                    'reproductor de música':'wmplayer.exe',
                    'Reproductor de música':'wmplayer.exe',
}
files={
                    'propuesta':'PROPUESTA INNOVADORA.docx',
                    'proyecto':'PROYECTO DIDÁTICO DEMOSTRATIVO.docx',
                    'consulta':'La velocidad.docx',
                    'lista':'lista.txt'
               }
volumen={
                    'cero':'0',
                    'uno':'10',
                    'dos':'20',
                    'tres':'30',
                    'cuatro':'40',
                    'cinco':'50',
                    'seis':'60',
                    'siete':'70',
                    'ocho':'80',
                    'nueve':'90',
                    'diez':'100',
                    '0':'0',
                    '1':'10',
                    '2':'20',
                    '3':'30',
                    '4':'40',
                    '5':'50',
                    '6':'60',
                    '7':'70',
                    '8':'80',
                    '9':'90',
                    '10':'100',
                    'máximo':'100',
                    'mitad':'50',
                    '25%':'25',
                    '75%':'75'
}
class asistente:
         def comandos(self):
             r = sr.Recognizer();
             with sr.Microphone() as source:
                print('Escuchando');
                audio = r.listen(source);
                while audio == '':
                      r = sr.Recognizer();
                      with sr.Microphone() as source:
                           print('Escuchando');
                           audio = r.listen(source);
             try :
                  print('reconociendo')
                  Query = r.recognize_google(audio,language='es-EC')
                  print(Query)
             except Exception as e:
                  print (audio)
                  print('No le he entendido, repita por favor')
                  return "None";
             return Query
         def hablar (self,  audio):
            engine=pyttsx3.init('sapi5')
            voices= engine.getProperty('voices')
            engine.setProperty('voices',voices[1].id)
            engine.setProperty('rate',150)
            engine.say(audio)
            engine.runAndWait()
         def escribir(self,f):
             self.hablar("Que quieres escribir?")
             escribe = self.comandos()
             f.write (escribe+os.linesep)
             f.close()
             self.hablar("Listo, puedes revisarlo")
             sub.Popen("lista.txt", shell = True)
         def accion(self):
              self.hablar("hola  me presento soy iris, tu asistente virtual, dime, en que te puedo ayudar?")
              while True:
               if keyboard.is_pressed("win+shift+i"):
                    take = self.comandos()
                    decision = take
                    if "Reproduce" in decision:
                         music = decision.replace('Reproduce', '')
                         print ("Reproduciendo" + music)
                         self.hablar("Reproduciendo" + music)
                         pywhatkit.playonyt(music)
                    elif "Busca" in decision:
                         buscar = decision.replace('Busca','')
                         wikipedia.set_lang("es")
                         wiki = wikipedia.summary (buscar, 1)
                         wiki=wiki.replace('[1]',"")
                         wiki=wiki.replace('[2]',"")
                         wiki=wiki.replace('[3]',"")
                         wiki=wiki.replace('[4]',"")
                         wiki=wiki.replace('[5]',"")
                         wiki=wiki.replace('[6]',"")
                         wiki=wiki.replace('[7]',"")
                         wiki=wiki.replace('[8]',"")
                         wiki=wiki.replace('[9]',"")
                         wiki=wiki.replace('[10]',"")
                         wiki=wiki.replace('[11]',"")
                         wiki=wiki.replace('[12]',"")
                         wiki=wiki.replace('[13]',"")
                         wiki=wiki.replace('[14]',"")
                         wiki=wiki.replace('[15]',"")
                         wiki=wiki.replace('[16]',"")
                         wiki=wiki.replace('[17]',"")
                         wiki=wiki.replace('[18]',"")
                         wiki=wiki.replace('[19]',"")
                         wiki=wiki.replace('[20]',"")
                         wiki=wiki.replace('[21]',"")
                         wiki=wiki.replace('[22]',"")
                         wiki=wiki.replace('[23]',"")
                         wiki=wiki.replace('[24]',"")
                         wiki=wiki.replace('[25]',"")
                         wiki=wiki.replace('[26]',"")
                         wiki=wiki.replace('[27]',"")
                         wiki=wiki.replace('[28]',"")
                         print (buscar + ": "+ wiki)
                         self.hablar(wiki)
                    elif "página" in decision:
                         for site in sites:
                              if site in decision:
                                   sub.call(f'start chrome.exe {sites[site]}', shell = True)
                                   self.hablar(f'Abriendo {site}')
                    elif "abre el programa" in decision:
                         for progama in progamas:
                              if progama in decision:
                                   sub.call(f'start {progamas[progama]}', shell = True)
                                   self.hablar(f'Abriendo {progama}')
                    elif "cierra el programa" in decision:
                         for progama in progamas:
                              if progama in decision:
                                   sub.call(f'taskkill /F /IM {progamas[progama]}', shell = True)
                                   self.hablar(f'Cerrando {progama}')
                    elif "abre el archivo" in decision:
                         for file in files:
                              if file in decision:
                                   sub.Popen([files[file]], shell = True)
                                   self.hablar(f'Abriendo {file}')
                    elif "escribe" in decision:
                         try:
                              with open("lista.txt", "w")as f:
                                   self.escribir(f)
                         except FileNotFoundError  as e:
                              file = open("lista.txt", "w")
                              self.escribir(file)
                    elif"Apaga el computador" in decision:
                         self.hablar("apagando el computador")
                         os.system("shutdown /s /t 30 " )
                    elif "sube el volumen" in decision:
                          sub.call(f'SetVol.exe +10', shell = True)
                          self.hablar(f'Subiendo el volumen')
                    elif "baja el volumen" in decision:
                          sub.call(f'SetVol.exe -10', shell = True)
                          self.hablar(f'Bajando el volumen')
                    elif "Pon el volumen" in decision:
                         for vol in volumen:
                              if vol in decision:
                                   sub.call(f'SetVol.exe {volumen[vol]}', shell = True)
                                   self.hablar(f'Poniendo el volumen al {vol}')
                    elif  "desactívate" in decision:
                         self.hablar('Chao, fue un gusto servirte')
                         break
if __name__=='__main__':
    Maam = asistente( )
    Maam.accion()