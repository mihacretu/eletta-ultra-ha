# Eletta Ultra · Home Assistant

Versiune experimentală pentru My Coffee Lounge EU. Monitorizarea folosește integrarea MIT [sk7n4k3d](https://github.com/sk7n4k3d/delonghi-daedalus-ha) 1.9.15. Am adăugat senzorul de stare, notificările și butoanele de învățare și control. Am scos din interfață acțiunile pentru Aromatic și prepararea experimentală. Vezi LICENSE. Aceasta este o variantă independentă de proiectul original. Nu trimite problemele acestei variante către autorii lui.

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

Codul ECAM al aparatului tău nu a fost verificat. Integrarea îl verifică în directorul EU. Pentru alte coduri controlul este blocat. Sunt necesare și câmpurile FWWiFiVersion și DLAWSAgentVersion. Verifică întâi dacă poți porni și opri aparatul din aplicația oficială pe date mobile.

Primele teste se fac lângă aparat. Lasă loc pentru clătirea cu apă fierbinte, verifică tava, rezervorul și că nu se prepară nimic. Nu programa comenzi nesupravegheate.

1. Cu aparatul în standby, apasă „Învață Pornire” în HA. Așteaptă mesajul din notificările persistente HA. Pe Samsung folosește date mobile, cu Wi-Fi oprit, ca aplicația să folosească serviciul cloud.
2. În cele 40 de secunde pornește aparatul o singură dată din My Coffee Lounge. Așteaptă confirmarea în HA. Integrarea verifică răspunsul și trecerea la Idle. Dacă aceasta durează prea mult, învățarea poate eșua.
3. Când aparatul este pornit în repaus, apasă „Învață Oprire”. La notificare, oprește-l din aplicația oficială. Așteaptă confirmarea Standby.
4. Activează manual entitățile dezactivate „Pornire” și „Oprire” în setările dispozitivului după confirmări. Le poți adăuga în tabloul de bord. Fiecare solicitare trimite cel mult o comandă. Așteaptă minimum 60 s între comenzi. Oprirea cere standby prin software, fără întreruperea alimentării.
5. Dacă rezultatul este incert, verifică fizic aparatul înainte de orice altă acțiune. Controlul rămâne blocat până la o nouă învățare reușită. O schimbare a identității aparatului sau a versiunilor urmărite cere reînvățare.

## Limite și verificare

Aplicația Android 1.5.0 folosește AWSCloudApplianceConnection.sendCommand pentru WebSocket LAN sau MQTT cloud. În cloud, modul de învățare cere acces numai la canalul de comenzi al aparatului deținut, la răspunsuri și la starea lui. Nu publică o comandă de control în timpul învățării. Acceptă numai un mesaj MachineUI cu structura strictă din button.py, răspuns OK cu același RequestId și o versiune nouă de stare. Salvează local codurile numerice și o amprentă a aparatului și firmware-ului, fără capturi brute.

Serviciul poate refuza abonarea sau poate livra comanda numai aparatului. Mesajele Eletta pot avea alt format. În aceste cazuri folosește aplicația oficială. Nu au fost testate permisiunile brokerului, firmware-ul tău sau încărcarea într-o instanță HA reală. Testele locale au simulat schimburile de mesaje. Nu s-au trimis comenzi reale.

Pentru revenire, elimină varianta personalizată din custom_components și restaurează copia anterioară, apoi repornește HA. Nu șterge asocierea din My Coffee Lounge.
