# Revisione 8 · correzione regressioni 720p/480p ed esecuzione ARM su rootfs NAC reale su PC

> Stato: **verificato su PC (Unicorn + Keystone + `qemu-arm-static` su rootfs `44.07.33.32_NAC-r0` montata `ro`)**. Nessuna prova su NAC fisico, nessun telefono USB collegato e nessuna installabilità su veicolo dimostrata.

## 1. Correzioni introdotte nella Revisione 8

La revisione 8 (branch `fix/whd-rev8-regressions`, commit `c32250d`) corregge tutte le regressioni rilevate sulla revisione 7:

- **`native_fallback_profiles.s` & `native_fallback_mode2.s`**: calibrati i margini dei profili secondari **720p** (`1280×480` utili, margine verticale totale `240`) e **480p** (`800×300` utili, margine verticale totale `180`, rapporto 8:3 preservato).
- **`native_ecran45_whd_720p.s`, `native_hmi_primary.s`, `native_hmi_fallback.s`, `native_hmi_tail.s`**: riallineato il calcolo delle dimensioni HMI per i profili primario e secondari senza alterare le geometrie adiacenti.

### Verifiche riproducibili su PC

| Controllo | Comando | Esito |
| --- | --- | --- |
| Suite pubblica sintetica | `python tools/run_public_tests.py` | **58 / 58** superati |
| Riproducibilità assembly Keystone | `python verifica_asm.py` | **11 / 11** corrispondenti al piano |
| Audit lista profili video (Rev 8) | `PYTHONPATH=. python tools/audit_profile_lists.py --rootfs /percorso/rootfs` | **11 / 11** casi superati (`pass: true`) |
| Generazione bundle offline Rev 8 | `python patch_fullscreen_lab.py prepare --rootfs ... --ui-file ... --with-projection-crop --automatic-video-profile --output rev8_bundle` | Bundle generato e ripristino byte-exact verificato |

## 2. Esecuzione ARM reale su rootfs NAC Wave 4 su PC (`qemu-arm-static`)

Per superare i limiti dei soli test su stub, i 5 file del bundle Rev 8 sono stati montati in RAM (`mount --bind` sopra una copia overlay di `rootfs-emmc.fsn` montata rigorosamente **in sola lettura `ro`**):

1. **Inizializzazione persistenza e tema HD su PC**:
   - Installazione delle chiavi di fabbrica da `ovip-int-core-emb-registry-ids-swl-psa_44.07.33.32_NAC-r0_armv7a.ipk` (`PSA_NAC_WAVE2_B0_ALL_ResourceInstallation_PSA.tar.gz`) tramite `persadmin_tool`.
   - Configurazione WHD 10″ (`ERG_OVIP_THD=0x0780`, `ERG_OVIP_TVD=0x02D0`, `ERG_OVIP_DME_BTEL_DAT_DG_BRAND_CFG_000=0x02`, `ERG_OVIP_E3W_BTEL_DAT_DG_CARLINE_002=0x23`, `ERG_OVIP_EEN_BTEL_AAP_ON_OFF_000=0x01`) ed estrazione risorse `ui-pixel-hd.tar.gz*`.
   - Collegamento simbolico ufficiale via `UIFwkLinker` (`Pixel_hd`).
2. **Sequenza di risveglio software NAC su D-Bus**:
   - Avvio di `dbus-daemon`, `dlt-daemon`, `NodeStateManager`, `ssw_pers_cache_svc`, `pers_admin_svc`, `CarInfo`, `ApplicationFwkCore`, `UIFwkMasterProcess`, `SurfaceManager`.
   - Transizioni D-Bus: `SetNodeState(7)` (`FullyOperational`), `SetSessionState("ProductLcSession", "NodeStateMachine", 1, 32)` (`LcAppMger_UserOn`), quindi `sltLUCEnable` su `org.ovip.uifwk /Public/Broker`.
3. **Esecuzione dei binari ARM Rev 8 con rendering software (`Xvfb :20` + Mesa `softpipe`)**:
   - `conn_AndroidAutoProjection.out` (Rev 8) avviato e registrato su D-Bus come `com.contiautomotive.AAPService`.
   - `AndroidAutoApp` con `libAAutoHMILib.so.1.0.0` (Rev 8) e `libAndroidAutoAppLogic.so` (Rev 8) ha registrato gli schermi (`INTERNET_0033Skin`, `CACHE_NONE`) e negoziato nei log nativi:
     - `sgnScreenSize 1920 x 1080  w margin: 0  h margin: 360`
     - `getVisibleArea() visibleArea.width()= 1920 720 0 0`
   - `HMIInternalApplication` (Rev 8) e `SettingsApp` hanno renderizzato le superfici `1920×720` (bande laterali `320 px` + area centrale `1280×720`) su framebuffer PC.

## 3. Limiti residui e protocollo non distruttivo su banco

- **Perché le bande restano visibili senza telefono**: per progettazione della Rev 8, `libHMIInternalApplication.so.1.0.0` mantiene le bande laterali sulle applicazioni native (`SettingsApp`, ecc.) e le nasconde soltanto quando `INTERNET_0033SkinLogic` ottiene il focus nativo durante una sessione Android Auto USB attiva (`/dev/usb_accessory` assente su PC).
- **Perché non è ancora testabile direttamente sul veicolo**: la firma CMS (`CMS_verify` `0x2040`) impedisce l'installazione via USB e il decoder H.264 VPU / `wayland-viv-compositor` non sono stati testati su hardware reale.
- **Prossimo passo sicuro (solo su NAC da banco)**: alimentare un NAC Wave 4 d'occasion sur table con sveglia CAN `125 kbps` (`0x036` / `0x0F6`), eseguire un backup completo eMMC/NAND, e applicare i 5 file del bundle Rev 8 esclusivamente in RAM (`mount --bind` da `/tmp/rev8`) con riavvio dei soli 3 servizi interessati (`oip-pi-androidauto`, `ovip-sys-connsrv-androidauto`, `ovip-sys-hmi-uifwkappprocess`), così che un semplice riavvio ripristini il firmware originale al 100 %.
