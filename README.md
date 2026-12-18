# Eletta Ultra · Home Assistant

Versiune experimentală pentru My Coffee Lounge EU. Monitorizarea folosește integrarea MIT [sk7n4k3d](https://github.com/sk7n4k3d/delonghi-daedalus-ha) 1.9.15. Am adăugat senzorul de stare, notificările și comutatorul și butoanele de control. Am scos din interfață acțiunile pentru Aromatic și prepararea experimentală. Vezi LICENSE. Aceasta este o variantă independentă de proiectul original. Nu trimite problemele acestei variante către autorii lui.

## Instalare prin HACS

1. În HACS → ⋮ → Custom repositories adaugă `https://github.com/mihacretu/eletta-ultra-ha` cu tipul Integration.
2. Caută Eletta Ultra, descarcă și repornește Home Assistant. Continuă cu pasul 3 din secțiunea următoare.
3. Șablonul pentru notificări se importă separat. În Setări → Automatizări și scene → Șabloane → Importă folosește [acest link](https://github.com/mihacretu/eletta-ultra-ha/blob/main/blueprints/automation/eletta/stare.yaml).
4. Dacă ai instalat anterior varianta manuală cu domeniul delonghi_daedalus, dezactiveaz-o înainte de configurare. Configurația nu se transferă automat.

## Instalare manuală

1. Fă o copie de siguranță Home Assistant. Dacă există deja eletta_ultra, păstrează o copie a directorului și evită instalarea în paralel sau suprascrierea prin HACS. Varianta HACS folosește un domeniu distinct. Dezactivează integrarea Daedalus anterioară pentru a evita sesiuni duplicate.
2. Extrage arhiva. Copiază folderul eletta_ultra din custom_components în /config/custom_components/. Verifică existența fișierului /config/custom_components/eletta_ultra/manifest.json. Copiază și blueprints/automation/eletta în /config/blueprints/automation/. Repornește Home Assistant.
3. În Setări → Dispozitive și servicii → Adaugă integrare caută My Coffee Lounge. Selectează EU, autentifică-te direct în Home Assistant și alege aparatul din cont. Activează telemetria cloud. Dacă este cerută adresa LAN, folosește IP-ul aparatului din router și verifică certificatul în rețeaua proprie. Home Assistant păstrează datele sesiunii în configurație. Protejează copiile de siguranță.
4. Pe pagina dispozitivului verifică „Stare espressor”, conexiunea, alarmele și contoarele raportate de aparat. Pentru acces din afara casei folosește conexiunea la Home Assistant deja configurată pe telefon.
5. Opțional, în Setări → Automatizări și scene creează o automatizare din șablonul Eletta Ultra. Selectează senzorul de stare și telefonul Android cu Companion. Notificarea deschide aplicația oficială la atingere. Detectarea tranzițiilor depinde de frecvența actualizărilor cloud.

## Control experimental · numai ECAM47080 deținut în EU

Versiunea 0.2.0 elimină învățarea. Activează telemetria cloud și repornește Home Assistant după actualizare. Pe pagina dispozitivului apar **Pornire**, **Oprire** și **Alimentare espressor**. Ultimul afișează starea raportată, care poate întârzia. Elimină din dashboard vechile butoane de învățare dacă le-ai adăugat manual.

Primele teste se fac lângă aparat. Verifică tava și rezervorul, lasă duzele libere pentru clătirea cu apă fierbinte și evită automatizările nesupravegheate. Din Standby apasă o singură dată Pornire. Așteaptă Idle și minimum un minut de la comandă înainte să testezi Oprire. Aceasta solicită revenirea în Standby. Comenzile sunt blocate în timpul preparării sau inițializării.

Integrarea verifică proprietatea în EU, modelul și prezența versiunilor firmware. Trimite cel mult un mesaj MachineUI per acțiune, cu TurnOnOff 2 pentru pornire sau 1 pentru oprire, valori deduse static din aplicația Android 1.5.0. Cere răspuns OK pentru aceeași solicitare și o stare finală actualizată. Funcția este experimentală, testată cu simulări. Compatibilitatea cu firmware-ul tău trebuie verificată.

Dacă răspunsul este incert, verifică fizic aparatul înainte de orice altă acțiune. Nu repeta automat. Pentru deblocare este necesară o stare nouă, diferită de cea inițială, eventual prin aplicația oficială. Așteaptă cel puțin un minut între solicitări.
