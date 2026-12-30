# Kusuri • Udhëzues për Orneltin

## Prova pa instalim

Hap Kusuri-Demo.html me Chrome. Te KS-1042 zgjidh një nga pyetjet dhe shtyp Replay investigation. Kjo pjesë riprodhon një ekzekutim të ruajtur. Për të parë llogaritë në veprim, hiq shenjën pranë H-912. Diferenca mbetet 84 €, por tani mbetet vetëm një shpjegim. Reset e kthen siç ishte.

## Prova me AI të vërtetë në Windows

1. Nxirre ZIP-in me Extract All. Instalo [Python](https://www.python.org/downloads/) 3.12 ose më të ri dhe [Ollama](https://ollama.com/download/windows). Hape Ollama.
2. Në Start kërko PowerShell. Shkruaj `ollama pull qwen3:0.6b` dhe prit shkarkimin. Ky hap kërkon internet. Modeli ruhet në kompjuter dhe nuk ka nevojë për çelës API.
3. Hape Start-Windows.cmd nga dosja e nxjerrë. Herën e parë instalohen paketat nga interneti. Mbaje dritaren e komandave hapur. Nëse faqja nuk hapet vetë, shko te http://127.0.0.1:8765.
4. Kontrollo që te Local agent të shfaqet Ready. Shkruaj “Could a refund explain the difference?” dhe kliko Investigate. Prova e parë mund të zgjasë ndërkohë që modeli ngarkohet.
5. Kur mbaron, mbylle serverin me Ctrl+C. Para kësaj përdor Export case nëse do të ruash hetimin. Kufizohu te të dhënat fiktive.

Nëse sheh Offline, komanda `ollama list` duhet të tregojë qwen3:0.6b. Provo Check model pasi të hapësh Ollama. Nëse programi nuk nis, provo `py -3 app.py --open` nga dosja e projektit në PowerShell. Nëse porta është e zënë, kontrollo nëse e ke nisur më parë.

## Kush bën çfarë?

- Ollama është programi që ekzekuton modelin në kompjuter.
- Qwen3 është modeli i trajnuar më parë. Nuk kemi trajnuar model të ri.
- Agjenti ynë është logjika në agent.py. Ai i jep modelit një listë veprimesh dhe ia tregon rezultatet për të zgjedhur hapin tjetër. Ka deri në katër hapa. Nuk mund të lëvizë para.
- ledger.py është kontrolli matematikor. Provon çdo kombinim një herë, me vlera të plota në centë. Nëse modeli zgjedh fillimisht një dokument të gabuar, shuma e llogaritur mbetet e njëjtë.
- app.py lidh ndërfaqen me këto dy pjesë. Punon vetëm në kompjuterin lokal. Nuk lidhet me banka.

## Prova me dokumente

Te KS-1042, në panelin Case memory shto `examples/statement.pdf`. Pyet “Was the H-912 hold deducted?” dhe kontrollo faqen e cituar. Dokumenti thotë që bllokimi u lirua para pagesës. Hiq shenjën te H-912. Mbeten rimbursimi prej 60 € dhe tarifa prej 24 €. Provo edhe `examples/advice.xlsx` për citimin e rreshtit.

Dy role përdorin të njëjtin model. Hetuesi zgjedh kontrollet. Analisti i dokumenteve zgjedh një fragment nga kërkimi me fjalë kyçe. Python kontrollon në mënyrë të pavarur sa kombinime përputhen. Citimi mund të jetë i pasaktë për pyetjen, prandaj krahasoje me burimin.

SQLite ruan tekstin dhe deri në 20 shkëmbime për rastin. Pyetja e mëparshme vjen vetëm nga i njëjti skenar. Dokumenti i ri fshin historikun e bisedës për rastin. Clear case heq edhe tekstet e ruajtura. Përdor vetëm dokumente fiktive të besueshme.

## Prezantimi për intervistë

“Imagine a shop expecting 1,880 euros and receiving 1,796. Two explanations fit the 84-euro gap. Kusuri uses a local model to decide which evidence to inspect first. Python checks the arithmetic and shows the alternatives. I can remove one assumption and show exactly why the result changes.”

Nëse të pyesin për AI, shpjego rolin e Codex në shkrimin e kodit dhe testeve. Dallo pjesën që ke provuar dhe ndryshuar vetë nga ajo që je duke mësuar.

**Pse s’mjafton shpjegimi i parë?** Bllokimi 84 € dhe kombinimi 60 € + 24 € janë të barabartë. Vetëm dokumentet e procesorit mund të konfirmojnë shkakun. Asnjëra mundësi nuk ka automatikisht probabilitet 50%.

**Çfarë pyetjeje ia vlen të bësh?** Për çdo dokument numëro sa kombinime e përdorin dhe sa nuk e përdorin. Kërko dokumentin ku grupi më i madh i mbetur është sa më i vogël. Për dy mundësi, ndarja 1 me 1 është ideale.

**Pse maksimumi 16 zbritje?** Çdo zbritje përfshihet ose jo. Me 16 zbritje kemi 2 në fuqi 16 minus 1, pra 65 535 grupe joboshe. Për volume të mëdha do të duhej filtrimi sipas datës dhe referencës përpara kërkimit.

**A punon si bankë reale?** Jo. Ky është një laborator pajtimi pagesash me raste të simuluara. Transaksionet duhet të jenë grupuar paraprakisht. Nuk trajton këmbime valutore, anulime të pjesshme ose varësi komplekse mes dokumenteve.

## Ushtrim që mund ta bësh vetë

Bëj një kopje të examples/settlements.csv. Shto në fund një rresht të ri `KS-1042,H-900,hold,84.00`. Para importit parashiko rezultatin. Tani duhet të ketë tri mundësi sepse dy bllokime me të njëjtën shumë kanë ID të ndryshme. Pastaj ripërdor H-912 si ID. Importi duhet të refuzohet. Në PowerShell ekzekuto `py -3 -m unittest discover -s tests -v` dhe gjej testin për këtë rregull.

## Një provë shtesë për intervistën

Te KS-1042 kliko Export case. Zhvendose skedarin JSON pranë app.py. Në PowerShell, brenda kësaj dosjeje, shkruaj `py -3 verify.py kusuri-KS-1042.json examples/settlements.csv`. Prit rezultatin Consistent. Në një kopje të JSON ndrysho vetëm vlerën gap nga 8400 në 8401 dhe provo përsëri me kopjen. Kontrolli duhet të dështojë. Ky kontroll tregon përputhjen e llogaritjeve me CSV-në e dhënë. Nuk vërteton autenticitetin e dokumentit.
