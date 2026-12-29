# MAXmade 7.0.6.MAX68 | Prova del vivavoce per la [segnalazione #86](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/86)

Grazie per le prove sulla tua Clio Sporter con il Redmi 13C. La tua ultima foto conferma che hai installato MAX60. Questa versione sperimentale mantiene la riconnessione automatica di MAX60 e la correzione dei comandi musicali di MAX51. Finora abbiamo eseguito solo test offline.

Se subito dopo la connessione del vivavoce MediaNav riceve un elenco vuoto di telefoni associati, MAX68 conserva lo stato del vivavoce e richiede di nuovo l'elenco una sola volta. Se non riesce a identificare con certezza un telefono già associato, evita di aprire la rubrica. Non sappiamo ancora se sia questa la causa della scomparsa delle icone sulla tua unità.

## Prima di installare

- Questa prova è destinata al tuo MediaNav di prima generazione con **7.0.6.MAX60** che si avvia normalmente. Non usare il pacchetto se è in corso un altro aggiornamento o se l'unità si trova già in modalità di ripristino. Le unità Evolution di fabbrica e quelle più recenti non sono compatibili.
- Leggi la [guida alla compatibilità e al backup](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade#compatibility). Tieni a portata di mano il backup e il codice dell'autoradio. Un aggiornamento interrotto può rendere inutilizzabile l'unità.
- Estrai lo ZIP sul computer. Copia solo `upgrade.lgu` nella cartella principale di una chiavetta FAT32. A veicolo fermo, controlla che la versione proposta sia **7.0.6.MAX68**. Mantieni l'alimentazione stabile e lascia inserita la chiavetta durante tutti i riavvii e le verifiche. Prima di rimuoverla controlla la versione in **Impostazioni → Sistema → Versione sistema**.
- Se riappare il menu di ripristino o un errore, mantieni l'alimentazione e la chiavetta collegate. Annota il messaggio esatto e chiedi assistenza prima di procedere. Non sostituire i file e non forzare il riavvio.

## Prove a veicolo fermo

Mantieni l'associazione esistente e lo stesso nome del telefono. Lascia attivi chiamate e audio multimediale. Non servono log USB.

1. **Condivisione dei contatti e del registro chiamate disattivata.** Avvia MediaNav con il Bluetooth già acceso. Controlla le icone del segnale e della batteria, apri il menu Telefono e prova una chiamata, la musica e il tasto per la traccia successiva. Spegni e riaccendi il Bluetooth del Redmi e ripeti i controlli.
2. **Connessione ritardata.** Dopo lo spegnimento completo di MediaNav, riavvialo con il Bluetooth del telefono spento. Accendilo 30 secondi dopo la comparsa del menu principale. Alla prova successiva attendi quattro minuti. Verifica che il telefono si ricolleghi automaticamente e che le icone e i comandi restino disponibili. Scollega poi il telefono dal menu di MediaNav e controlla che rimanga scollegato per tre minuti.
3. **Solo se lo desideri.** Puoi lasciare la condivisione disattivata. Se vuoi provare la rubrica e puoi attivarla senza cancellare l'associazione, abilita la condivisione dei contatti e del registro chiamate. MediaNav potrebbe salvarne una copia locale. Ricollega il telefono, attendi la sincronizzazione e verifica che la rubrica e le chiamate recenti si aprano. Ripeti dopo due spegnimenti completi. Prova una chiamata in entrata e una in uscita.

Se il problema si ripresenta, verifica se funzionano la musica, il microfono e gli altoparlanti dell'auto durante una chiamata. Prova una riconnessione manuale e indica quali funzioni tornano disponibili. Se appare la rubrica sbagliata, interrompi la prova.

Basta una breve risposta su [#86](https://github.com/m-a-x-s-e-e-l-i-g/MediaNav-to-Evolution-Upgrade/issues/86) con la versione installata, il numero di riconnessioni riuscite sul totale, le autorizzazioni attive e il risultato delle prove. Non pubblicare nomi, numeri, foto della rubrica o log grezzi.
