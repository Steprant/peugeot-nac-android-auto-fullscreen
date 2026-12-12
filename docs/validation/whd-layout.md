# Android Auto sulla 2008 GT del 2020

Verifica del 12 dicembre 2026 per il display da 10″ e il NAC Wave 4 con firmware di riferimento `44.07.33.32_NAC-r0`.

**L’installazione resta aperta.** Il nuovo [modulo C](../../native/whd_layout.c) calcola il ritaglio video e le coordinate touch quando il sistema di bordo ha già assegnato alla proiezione una superficie di 1920 × 720. Sul NAC di serie l’area centrale analizzata è larga 1280 pixel. Il modulo da solo non può ottenere i 640 pixel riservati alle fasce laterali.

## Verifica della revisione 8 esterna

La [revisione di ntserveruser](https://github.com/ntserveruser/peugeot-nac-android-auto-fullscreen/tree/9302a10cc093067ae445a90dce7988c6e42b5f7d) aggiunge il profilo secondario 480p con 180 pixel di margine e riallinea la geometria logica. Nella copia esaminata ho riprodotto i 58 test pubblici e gli 11 confronti fra assembly e piano. Il controllo dell’inventario segnala 11 voci mancanti o diverse dal file delle impronte. Il generatore assegna al campo `pc_regression_status` il valore fisso `passed` senza eseguire l’audit. La verifica completa delle liste e l’avvio delle applicazioni con le librerie originali restano risultati dichiarati dall’autore. In questa esecuzione mancavano quelle librerie.

Il [controllo aggiuntivo](../../tools/review_whd_primary.py) esegue in Unicorn i frammenti ARM relativi ai margini automatici e alle dimensioni dell’interfaccia per il profilo principale. Usa le [84 scelte video registrate e il caso senza 1080p](automatic-profile-results.json), simula il tipo di schermo e seleziona direttamente il ramo del profilo principale. Si ferma prima del calcolo della densità e della registrazione diagnostica. Per ciascun ingresso verifica prima il risultato originale.

Le tre prove a tutta larghezza danno l’esito previsto. **Cinque degli 82 controlli cambiano una finestra che dovrebbe conservare le dimensioni originali.** Si tratta della richiesta 1280 × 480 per le classi di schermo 0, 1, 2, 3 e 6. È un risultato su dati di prova. Non dimostra un malfunzionamento sulla vettura. [Risultati completi](whd-primary-review-v8.json)

| Superficie richiesta | Fotogramma | Margine verticale video totale | Fotogramma logico atteso | Logico nella revisione 8 |
| --- | --- | --- | --- | --- |
| 1920 × 720 senza 1080p | 1280 × 720 | 240 | 1920 × 1080 | 1920 × 1080 |
| 1280 × 480 nelle cinque classi | 1280 × 720 | 240 | 1280 × 720 | 1920 × 1080 |

I dati del video coincidono. La combinazione di risoluzione e margine non consente di distinguere le due richieste. Ho lasciato invariato il generatore storico della revisione 7, che resta respinta. Non ho integrato automaticamente il codice della revisione esterna.

## Modulo indipendente

Il [contratto C](../../native/whd_layout.h) conserva le dimensioni richieste, la classe e il controllo della proiezione. Il chiamante usa una copia fresca della lista a ogni cambio di stato. La conversione riguarda soltanto la modalità automatica, le classi di prova 4 e 5 e la superficie esatta 1920 × 720 con Android Auto in primo piano. Vengono preservati l’ordine dei modi e i cinque campi accessori di ciascuno, inclusa la densità già presente. Le dimensioni del fotogramma logico e quelle del video sono calcolate separatamente.

| Video | Area visibile | Ritaglio sopra e sotto | Fotogramma logico | Margine logico sopra e sotto |
| --- | --- | --- | --- | --- |
| 1920 × 1080 | 1920 × 720 | 180 px per lato | 1920 × 1080 | 180 px |
| 1280 × 720 | 1280 × 480 | 120 px per lato | 1920 × 1080 | 180 px |
| 800 × 480 | 800 × 300 | 90 px per lato | 1920 × 1152 | 216 px |

Il [test ARM](../../tools/audit_whd_layout.py) compila il sorgente per Cortex-A9, lo esegue in memoria simulata e confronta i risultati con il riferimento geometrico basato su frazioni. La scelta del processore è un obiettivo di compilazione. Non identifica la scheda fisica.

- **85/85 profili principali**. Tre richieste panoramiche elaborate e 82 controlli invariati.
- **11/11 liste registrate**. Il test usa i campi originali del [registro precedente](profile-list-audit-v7.json). Non esegue il costruttore nativo delle liste né la revisione 7. Le due serie di prove si sovrappongono.
- **30 combinazioni** di modi e classi, 15 controlli su dati non validi o fuori ambito e controlli sugli argomenti nulli.
- **90 fotogrammi H.264 sintetici** decodificati da FFmpeg su PC. Per ogni profilo i quattro marcatori restano visibili e il quadrato centrale mantiene le proporzioni. I lati misurano 40, 60 e 96 pixel.
- **Touch**. In emulazione ARM sono stati controllati i due assi, i quattro angoli e i punti esterni. Su PC il [test esaustivo](../../native/test_whd_layout.c) ha confrontato tutte le 4.147.200 corrispondenze fra pixel del pannello e fotogramma nei tre modi. La gestione dei contatti attivi durante i cambi di schermata spetta al chiamante.

[Esiti ARM e video](whd-layout-arm.json). Il modulo opera su strutture proprie. Restano da verificare l’integrazione con l’applicazione nativa, la densità effettiva, la sessione USB con telefono, la decodifica sul NAC, il touch reale e le funzioni del veicolo.

## Distribuzione

Le [quattro risposte HTTP del 12 dicembre](distribution-headers-2026-12-12.json) hanno dimensione, ultima modifica ed ETag uguali alle osservazioni di novembre. Il confronto riguarda solo le intestazioni degli archivi conosciuti. Non verifica l’idoneità di una vettura specifica né il contenuto completo degli archivi.

Il [manuale Peugeot 2008 del 2020, pagina 26](https://public.servicebox.peugeot.com/APddb/modeles/2008.p2/eGuide_p24_ed01-20/pdfs/9999_9999_402_en-GB.pdf#page=28) descrive le fasce permanenti. [MyPeugeot](https://mypeugeot.peugeot.it/) offre gli aggiornamenti del touchscreen. Non ho trovato un aggiornamento documentato che abiliti questa modalità sulla 2008 in esame. Le app [WebPortal v1](https://developer.groupe-psa.io/webportal/v1/overview/infotainment-system/) dispongono di un’area distinta dalla proiezione e [non possono riprodurre video](https://developer.groupe-psa.io/webportal/v1/application/assets/). La proposta esterna segnalata il 9 dicembre richiede hardware aggiuntivo ed esclude dal proprio ambito la modifica dell’app Android Auto. Nessun pacchetto USB personalizzato è stato generato.

### Verifica delle opzioni di installazione sul NAC di serie

| Opzione controllata | Riscontro nella documentazione del costruttore |
| --- | --- |
| Impostazione `fullscreen` | [Stellantis distingue il NAC con WebPortal v1 dal sistema IVI con v2](https://developer.groupe-psa.io/webportal/). Il parametro [HMI.actionbarWindowDialog](https://developer.groupe-psa.io/webportal/v2/api-reference/hmi-actionbarwindowdialog) riguarda una finestra di dialogo di IVI. Non assegna spazio ad Android Auto sul NAC. |
| Comandi per le fasce laterali | Nell’[elenco delle API v1](https://developer.groupe-psa.io/webportal/v1/api-reference/list/), [hide](https://developer.groupe-psa.io/webportal/v1/api-reference/hmi-webbrowser-hide.html) e [show](https://developer.groupe-psa.io/webportal/v1/api-reference/hmi-webbrowser-show.html) segnalano quando il browser perde o riceve il focus. Nessun comando HMI pubblicato consente all’app di ridimensionare la proiezione. |
| Distribuzione come app | [Stellantis](https://developer.groupe-psa.io/webportal/v1/overview/app-validation/) assegna l’identificativo, convalida e distribuisce le app web. Questo canale non documenta il caricamento di moduli C nativi da USB. |
| Configurazione in officina | [Service Box](https://public.servicebox.peugeot.com/aides/DOC_OI/AP/documents/it_IT/AIDE/9905/navigation_apoi.html?id=sous_menu1%7C1_0) richiede il VIN o VIS per i bollettini tecnici. I bollettini della singola vettura restano da verificare. |

Il dato utile per procedere è il riferimento preciso di un aggiornamento o di una configurazione autorizzata per **Connect Nav Wave 4 con display da 10″** che estenda la superficie di proiezione alle due fasce laterali. L’ingrandimento di Maps nella finestra centrale non verifica questa funzione. Per la verifica di compatibilità con il costruttore usare un canale privato e tenere gli identificativi della vettura fuori dal repository.

## Riproduzione

Dalla radice del progetto con Python 3.12, le dipendenze in `requirements.txt`, FFmpeg con libx264 e Zig 0.13.0. È possibile omettere `--video` per eseguire le prove aritmetiche senza FFmpeg. Il file oggetto ARM viene compilato in una cartella temporanea. La prova esaustiva su PC è stata eseguita con GCC 14.2 e Zig 0.13.0.

```sh
python -m tools.audit_whd_layout --zig /percorso/zig --video
cc -std=c11 -O2 -Wall -Wextra -Werror -pedantic native/whd_layout.c native/test_whd_layout.c -o ../whd_test
../whd_test
```

Per ripetere il confronto esterno basta il [piano grafico pubblicato](https://github.com/ntserveruser/peugeot-nac-android-auto-fullscreen/blob/9302a10cc093067ae445a90dce7988c6e42b5f7d/automatic_profile_plan.json). Lo script controlla l’impronta SHA-256 prima della lettura dei frammenti. Il codice di uscita 1 segnala le cinque differenze osservate.

```sh
python -m tools.review_whd_primary ../rev8/automatic_profile_plan.json
```
