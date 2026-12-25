# Where the recordings come from

Every instrument in Swell is made from these 45 pieces of recording, 140 seconds in all. No oscillator is heard in them: the only two there are run far below hearing and make a held note drift. All three collections are published under CC0 1.0, so they may be used for anything, with or without credit. The people who made them are credited here anyway.

- **VCSL**, the Versilian Community Sample Library, by Versilian Studios LLC. https://github.com/sgossner/VCSL at commit `c1ea7bc`
- **FreePats glass of water**, recorded by Roberto of zenvoid.org. https://github.com/freepats/glass at commit `8b2fd2c`
- **Sonic Pi** sample set, one file. `perc_door` is https://freesound.org/people/hullum/sounds/415579/ by hullum. https://github.com/sonic-pi-net/sonic-pi at commit `68a38d0`

`tape.py` in this folder picks the pieces, filters off rumble, brings them to one level, joins them into one Opus file and writes it into `index.html`.

| Piece | What it is | From | File |
|---|---|---|---|
| `rub1` | Wine glass, rubbed | VCSL | `Idiophones/Friction Idiophones/Wine Glasses/Sustains/Fast/glass1_D#4_Fast_1_main.wav` |
| `rub2` | Wine glass, rubbed | VCSL | `Idiophones/Friction Idiophones/Wine Glasses/Sustains/Fast/glass2_F#4_Fast_1_Main.wav` |
| `rub3` | Wine glass, rubbed | VCSL | `Idiophones/Friction Idiophones/Wine Glasses/Sustains/Fast/glass4_D5_Fast_1_Main.wav` |
| `bow1` | Suspended cymbal, bowed | VCSL | `Idiophones/Struck Idiophones/Suspended Cymbal 1/susCymb1_bow_20.wav` |
| `bow2` | Suspended cymbal, bowed | VCSL | `Idiophones/Struck Idiophones/Suspended Cymbal 1/susCymb1_bow_17.wav` |
| `didge` | Didgeridoo, held | VCSL | `Aerophones/Lip Aerophones/Didgeridoo/Didgeridoo1_Sus8_Main.wav` |
| `bark` | Didgeridoo, barked | VCSL | `Aerophones/Lip Aerophones/Didgeridoo/Didgeridoo1_Bark1_Main_rr3.wav` |
| `sea` | Ocean drum | VCSL | `Membranophones/Other Membranophones/Ocean Drum/OceanDrum_Sus_3_Mid.wav` |
| `trem1` | Đàn tranh, tremolo | VCSL | `Chordophones/Zithers/Dan Tranh/Tremolo/C#2_Trem_1.wav` |
| `trem2` | Đàn tranh, tremolo | VCSL | `Chordophones/Zithers/Dan Tranh/Tremolo/G#2_Trem_1.wav` |
| `trem3` | Đàn tranh, tremolo | VCSL | `Chordophones/Zithers/Dan Tranh/Tremolo/D#3_Trem_1.wav` |
| `trem4` | Đàn tranh, tremolo | VCSL | `Chordophones/Zithers/Dan Tranh/Tremolo/B3_Trem_1.wav` |
| `thumb1` | Kalimba from Kenya | VCSL | `Idiophones/Plucked Idiophones/Kalimba, Kenya/Mbira6_Normal_MainSpirit_B2_k8_vl3_rr2.wav` |
| `thumb2` | Kalimba from Kenya | VCSL | `Idiophones/Plucked Idiophones/Kalimba, Kenya/Mbira6_Normal_MainSpirit_D#3_k9_vl3_rr2.wav` |
| `thumb3` | Kalimba from Kenya | VCSL | `Idiophones/Plucked Idiophones/Kalimba, Kenya/Mbira6_Normal_MainSpirit_G#3_k11_vl3_rr2.wav` |
| `thumb4` | Kalimba from Kenya | VCSL | `Idiophones/Plucked Idiophones/Kalimba, Kenya/Mbira6_Normal_MainSpirit_F#4_k14_vl3_rr2.wav` |
| `wire1` | Psaltery, plucked | VCSL | `Chordophones/Zithers/Psaltery, Bowed and Plucked/Pluck/BowedPsaltery_A#3_Main_Pluck_rr1.wav` |
| `wire2` | Psaltery, plucked | VCSL | `Chordophones/Zithers/Psaltery, Bowed and Plucked/Pluck/BowedPsaltery_E4_Main_Pluck_rr2.wav` |
| `wire3` | Psaltery, plucked | VCSL | `Chordophones/Zithers/Psaltery, Bowed and Plucked/Pluck/BowedPsaltery_C5_Main_Pluck_rr1.wav` |
| `wire4` | Psaltery, plucked | VCSL | `Chordophones/Zithers/Psaltery, Bowed and Plucked/Pluck/BowedPsaltery_F#5_Main_Pluck_rr3.wav` |
| `anvil1` | Anvil | VCSL | `Idiophones/Struck Idiophones/Anvil/Anvil_Hit1_v2_rr1_Mid.wav` |
| `anvil2` | Anvil | VCSL | `Idiophones/Struck Idiophones/Anvil/Anvil_Hit3_v3_rr1_Mid.wav` |
| `brake1` | Brake drum | VCSL | `Idiophones/Struck Idiophones/Brake Drum/BrakeDrum1_Susp_v1_rr1_Mid.wav` |
| `brake2` | Brake drum | VCSL | `Idiophones/Struck Idiophones/Brake Drum/BrakeDrum1_Hammer_v2_rr1_Mid.wav` |
| `brake3` | Brake drum | VCSL | `Idiophones/Struck Idiophones/Brake Drum/BrakeDrum2_Hammer3_v3_rr1_Mid.wav` |
| `gong` | Gong | VCSL | `Idiophones/Struck Idiophones/Gong 1/gong_mf.wav` |
| `scrape` | Gong, scraped | VCSL | `Idiophones/Struck Idiophones/Gong 1/gong_scrape_mf.wav` |
| `bell1` | Hand bell from Nepal | VCSL | `Idiophones/Struck Idiophones/Hand Bells, Nepalese/HB_1.wav` |
| `bell2` | Hand bell from Nepal | VCSL | `Idiophones/Struck Idiophones/Hand Bells, Nepalese/HB_3.wav` |
| `tree1` | Bell tree | VCSL | `Idiophones/Struck Idiophones/Bell Tree/Individual/BellTree_Hit_C5_rr1_Mid.wav` |
| `tree2` | Bell tree | VCSL | `Idiophones/Struck Idiophones/Bell Tree/Individual/BellTree_Hit_A#5_rr1_Mid.wav` |
| `flex` | Flexatone | VCSL | `Idiophones/Struck Idiophones/Flexatone/flexatone_long.wav` |
| `harp` | Đàn tranh, strings swept | VCSL | `Chordophones/Zithers/Dan Tranh/FX/FX_03.wav` |
| `door` | Door, slammed | Sonic Pi | `etc/samples/perc_door.flac` |
| `hide1` | Bass drum | VCSL | `Membranophones/Struck Membranophones/Bass Drum 1/BDrumNew_hit_v7_rr1_Sum.wav` |
| `hide2` | Bass drum | VCSL | `Membranophones/Struck Membranophones/Bass Drum 1/BDrumNew_hit_v5_rr1_Sum.wav` |
| `skin1` | Frame drum | VCSL | `Membranophones/Struck Membranophones/Frame Drum/HDrumS_HitMuted_v3_rr1_Sum.wav` |
| `skin2` | Frame drum | VCSL | `Membranophones/Struck Membranophones/Frame Drum/HDrumL_Hit_v3_rr2_Sum.wav` |
| `bead1` | Cabasa | VCSL | `Idiophones/Struck Idiophones/Cabasa/Cabasa1_Hit_rr1_Mid.wav` |
| `bead2` | Cabasa | VCSL | `Idiophones/Struck Idiophones/Cabasa/Cabasa1_Rub_v2_rr2_Mid.wav` |
| `sleigh` | Sleigh bells | VCSL | `Idiophones/Struck Idiophones/Sleigh Bells/Sleighbells_Hit_rr1_Mid.wav` |
| `log1` | Slit drum | VCSL | `Idiophones/Struck Idiophones/Slit Drum/LogDrumLo_MedM_v3_rr1_Sum.wav` |
| `log2` | Slit drum | VCSL | `Idiophones/Struck Idiophones/Slit Drum/LogDrumHi_MedM_v3_rr1_Sum.wav` |
| `tap1` | Glass of water, tapped | FreePats glass | `samples/B4_01.flac` |
| `tap2` | Glass of water, tapped | FreePats glass | `samples/A5_01.flac` |
