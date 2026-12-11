# Country and sea definitions of the coastline dataset

This document records which water counts as sea and which country each piece of coast is counted in, with the research behind each rule (December 2026). The dataset and its method: https://quizebra.com/geography/coastline/

## Summary: three tests

The most respected sources settle almost every case with three simple tests. **Sea test:** sea is the world ocean plus any water joined to it at sea level, so the Caspian, Aral and Dead Sea do not count. Fjords, estuaries and connected lagoons do count, followed along the natural shoreline. **Territory test:** a place counts with its state when it is an ordinary part of that state, such as French Guiana, the Canaries, Aland, Hawaii or Galapagos. A place with its own statute stays out of all 197 units: Greenland, the Faroes, Puerto Rico, Hong Kong, the French Pacific collectivities and the British territories. **Dispute test:** the UN position decides, and military control does not move an area. That puts Crimea in Ukraine, Somaliland in Somalia and Northern Cyprus in Cyprus. It leaves Western Sahara out of Morocco, as an area counted for no unit. Western Sahara is not one of the 197 countries, so its coast is counted in none; above all not in Morocco, which the CIA Factbook merged with Western Sahara in 2021. Both map inputs need a few adjustments: OpenStreetMap and Natural Earth both treat the Caspian as sea, and Natural Earth's default layer follows control on the ground in a handful of places, Crimea and Somaliland among them.

## The ocean connection test removes the Caspian

The official status sources say the Caspian is not sea. The UN's list of landlocked developing countries includes **Kazakhstan, Azerbaijan, Turkmenistan and Uzbekistan** ([UNCTAD](https://unctad.org/topic/landlocked-developing-countries/list-of-LLDCs)). The CIA Factbook gives Kazakhstan **"0 km (landlocked)"**, with its Caspian and Aral shores only in a note ([CIA archive 2021](https://www.cia.gov/the-world-factbook/about/archives/2021/countries/kazakhstan)). Even for Iran and Russia, the Factbook lists Caspian shore as a separate note and never in the coastline figure. It treats the Dead Sea the same way for Israel, Jordan and the West Bank ([Wikipedia coastline list](https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_length_of_coastline)).

The geometry sources do the opposite, but they say openly that the Caspian is an exception. OpenStreetMap defines the coastline as the mean high water springs line at the edge of the sea. It states that **"the only water body without level connection to the oceans that is using this tag is the Caspian Sea"** ([OSM wiki](https://wiki.openstreetmap.org/wiki/Tag:natural=coastline)). Natural Earth's coastline includes the Caspian, "which is technically a lake" ([Natural Earth](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-coastline/)). The WRI figures, built from World Vector Shoreline at one scale, also include Caspian shores ([Wikipedia coastline list](https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_length_of_coastline)). The 2018 Caspian convention calls it a "body of water" and avoids deciding the question ([Wikipedia](https://en.wikipedia.org/wiki/Convention_on_the_legal_status_of_the_Caspian_Sea)). The tally is two status sources against three geometry sources. For a public dataset the status view is used: readers learn "Kazakhstan is landlocked" from the UN list and from atlases. OpenStreetMap's own test (a level connection to the ocean) also excludes the Caspian once the exception is removed. Every source agrees on the rest: the **Aral and Dead Sea are not sea**, and the **Black Sea, Sea of Azov and Baltic are sea**.

Where the sea ends inside the land is less contested than it looks. UNCLOS closes river mouths with straight lines and closes bays up to 24 nautical miles ([ILA baselines report](https://cil.nus.edu.sg/wp-content/uploads/2015/10/Baselines_Final_Report_Sofia_2012.pdf)). Those lines exist to measure maritime zones, not shoreline length. Mapping and statistics follow the water. NOAA's tidal shoreline runs "to the head of tidewater or to a point where tidal waters narrow to a width of 100 feet" ([NOAA](https://coast.noaa.gov/data/docs/states/shorelines.pdf)). OpenStreetMap cuts wide rivers somewhere between the mouth and the top of the tidal section ([OSM wiki](https://wiki.openstreetmap.org/wiki/Tag:natural=coastline)). For a box-counting index, the exact river cut barely matters, while fjords and lagoons matter a lot. Following the OpenStreetMap shoreline as mapped is the common, defensible choice. No international body publishes a binding definition of coastline length. The Factbook does not even state its measuring scales, so its figures are not comparable between countries ([Wikipedia coastline list](https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_length_of_coastline)). One source and one method for all 197 units, as WRI did, is the strongest defense.

## Integral parts count, places with their own statute do not

The main country lists split along one clear line. The **five French overseas regions, Azores, Madeira, Canaries, Ceuta, Melilla, Aland and Caribbean Netherlands** count with their state. This holds in the Factbook, the World Bank, Natural Earth's country layer, Wikipedia's state totals and national statistics. INSEE's default "France" covers 101 departments, the overseas regions included ([INSEE](https://www.insee.fr/fr/metadonnees/definition/c1696)). The Factbook's Spain area "includes two autonomous cities (Ceuta and Melilla)" and the Canaries, and its Portugal area "includes Azores and Madeira Islands" ([Factbook Spain](https://raw.githubusercontent.com/factbook/factbook.json/master/europe/sp.json); [Factbook Portugal](https://raw.githubusercontent.com/factbook/factbook.json/master/europe/po.json)). The same holds outside Europe for Hawaii, Alaska, Galapagos, Easter Island, Andaman and Nicobar, Socotra and Zanzibar. None of them has a country-level entry anywhere ([Natural Earth map units](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_0_map_units.geojson)).

Every source keeps places with their own statute separate: the French collectivities, Greenland, Faroe, Aruba, Curacao, Sint Maarten, the British territories and Crown Dependencies. The same goes for the US territories, Hong Kong, Macau, the Cook Islands, Niue, Tokelau and the Australian external territories. The Factbook's US area "includes only the 50 states and District of Columbia, no overseas territories" ([Factbook US](https://raw.githubusercontent.com/factbook/factbook.json/master/north-america/us.json)). Statistics Denmark's reference area excludes Greenland and the Faroes ([DST](https://dst.dk/en/Statistik/dokumentation/documentationofstatistics/land-accounts/statistical-presentation)). China's statistics office says its data "do not cover Hong Kong SAR, Macao SAR and Taiwan Province" ([NBS](https://www.stats.gov.cn/sj/ndsj/2024/html/sme29.htm)).

Two traps break the obvious shortcuts. First, **having an ISO or UN M49 code does not make a place separate.** M49 and ISO code all five French overseas regions, Aland and Caribbean Netherlands, yet the majority counts all of them with their state ([UNSD M49](https://unstats.un.org/unsd/methodology/m49/overview/)). The ISO shortcut works outside Europe but fails inside it. Second, **EU membership is not the test either.** Saint Martin is in the EU, but every list treats it as separate. Caribbean Netherlands is outside the EU, but Wikipedia and Natural Earth count it with the Netherlands ([Wikipedia area list](https://en.wikipedia.org/wiki/List_of_countries_and_dependencies_by_area)). The resulting line: French Guiana counts with France, Greenland does not count with Denmark. Autonomy alone does not exclude a place, because Aland is autonomous and still counts with Finland.

The sources split evenly in only one case: **Svalbard and Jan Mayen.** Norway's statistics office counts them in the Kingdom's 384,483 km2, and so do Wikipedia and Natural Earth's Norway polygon ([SSB](https://www.ssb.no/natur-og-miljo/statistikker/arealdekke)). M49, ISO and the Factbook list them separately, and the Factbook's Norway coastline excludes them ([Factbook Norway](https://raw.githubusercontent.com/factbook/factbook.json/master/europe/no.json)). Bouvet Island is a dependency in every source except Natural Earth's country layer.

## UN positions decide disputes, and control on the ground does not

The UN, ISO, the World Bank and the Factbook agree on every area where the General Assembly or Security Council has taken a position. GA resolution 68/262 asks states not to recognize any change in **Crimea's** status ([UN Digital Library](https://digitallibrary.un.org/record/767565)). GA resolution ES-11/4 does the same for **Donetsk, Luhansk, Zaporizhzhia and Kherson** ([UN press](https://press.un.org/en/node/308287)). World Bank land areas count Crimea in Ukraine, Somaliland in Somalia and Northern Cyprus in Cyprus. They also exclude Western Sahara from Morocco, at **446,300 km2** ([World Bank API](https://api.worldbank.org/v2/country/MAR/indicator/AG.LND.TOTL.K2?format=json&mrv=1)). Natural Earth is the outlier by design. Its policy is to show borders "according to their de facto status", which puts Crimea under Russia and Somaliland as its own state. It invites users to "mashup" its disputed-area files to match their own view ([NE policy](https://www.naturalearthdata.com/about/disputed-boundaries-policy/); [NE admin-0](https://www.naturalearthdata.com/downloads/10m-cultural-vectors/10m-admin-0-countries/)).

Three cases show the test at work. **Crimea = Ukraine** has four major sources behind it, against Natural Earth's de facto default. **Somaliland = Somalia** has the same four. Israel's recognition in December 2025 was the first by any UN member, and Somalia and the African Union condemned it ([Al Jazeera](https://aljazeera.com/news/2025/12/26/israel-becomes-first-country-to-recognise-somaliland)). **Western Sahara as its own area** is also the majority view. ISO gives it code EH, the World Bank leaves it out of Morocco, and Natural Earth draws it as its own "Indeterminate" unit. Security Council resolution 2797 (2025) made Morocco's autonomy plan the basis for talks. Council members stated that the vote "does not constitute a recognition of Moroccan sovereignty" ([UN press SC/16208](https://press.un.org/en/2025/sc16208.doc.htm); [HRW](https://www.hrw.org/news/2026/03/25/un-western-sahara-peoples-self-determination-at-risk)). The Factbook is the outlier here. After the US recognized Moroccan sovereignty in 2020, the CIA dropped its Western Sahara entry. Morocco's area then jumped from 446,550 to **716,550 km2** ([CIA archive 2021](https://www.cia.gov/the-world-factbook/about/archives/2021/countries/morocco); [Factbook archive](https://github.com/MilkMp/CIA-World-Factbooks-Archive-1990-2025)).

Where the UN only marks an area as "final status not determined" ([UN map disclaimer](https://unctad.org/map-disclaimer)), Natural Earth and the Factbook assign it to the state that runs it. That gives Hala'ib to Egypt, the southern Kurils to Russia, Essequibo to Guyana and each part of Kashmir to its administrator. They make one exception: small island groups claimed by several states. The Factbook keeps the **Spratly (926 km) and Paracel (518 km)** islands as separate entries. Natural Earth gives the Paracels to China, which runs them ([Factbook archive](https://github.com/MilkMp/CIA-World-Factbooks-Archive-1990-2025); [natural-earth-vector](https://github.com/nvkelso/natural-earth-vector)). WRI goes furthest and leaves disputed areas out of all country totals ([Wikipedia coastline list](https://en.wikipedia.org/wiki/List_of_countries_by_length_of_coastline)). No source writes the "default to the administrator" rule down in words. It is inferred from what the sources do.

## Rules applied

1. **Sea is the world ocean plus all water joined to it at sea level.** Lakes and inland seas do not count, including the Caspian, Aral Sea, Dead Sea and Sea of Galilee. *Sources:* UN landlocked list, CIA Factbook, OSM's own level-connection test. *How common:* universal for the Aral and Dead Sea. For the Caspian, it is the official status view. *Split:* OSM, Natural Earth and WRI count the Caspian shore as coastline.
2. **The coastline is the OpenStreetMap shoreline (mean high water springs), followed into bays, fjords, estuaries and lagoons that are open to the sea.** Rivers are cut where OSM cuts them. Closed coastal lakes are lakes. UNCLOS closing lines are not used. *Sources:* OSM wiki, NOAA tidal shoreline, WRI/World Vector Shoreline. *How common:* standard for shoreline statistics. *Split:* the legal baselines in UNCLOS Articles 7, 9 and 10 serve maritime zones only.
3. **Use one source and one method for all 197 units.** *Sources:* WRI's single-scale method. *How common:* the only published global method that is consistent. *Split:* the Factbook's scales are unstated, so its values do not compare between countries.
4. **Ordinary parts of a state count with it:** regions, departments, provinces, autonomous regions and special municipalities. *Sources:* Factbook, World Bank, Natural Earth country layer, Wikipedia state totals, INSEE, Statistics Denmark, US Census. *How common:* 5 of 7 references for every such area. *Split:* M49 and ISO give the French overseas regions, Aland and Caribbean Netherlands their own codes. Natural Earth separates Aland.
5. **Places with their own statute are separate and outside the 197:** dependencies, overseas collectivities, constituent countries, special administrative regions, external territories and freely associated territories. Their coastline counts for no unit. *Sources:* all references agree. *How common:* universal. *Split:* only Natural Earth, which puts Tokelau inside New Zealand and Bouvet inside Norway.
6. **Where the UN General Assembly or Security Council has a position, follow it; control on the ground never moves an area.** *Sources:* UN, ISO, World Bank, Factbook. *How common:* four of five major publishers. *Split:* Natural Earth's default layer shows de facto control. The Factbook breaks the rule for Western Sahara.
7. **Where the UN has no position and one state runs the area, count it with that state.** *Sources:* Natural Earth default, Factbook. *How common:* majority practice, never stated in words. *Split:* WRI leaves all disputed areas out.
8. **Areas with no recognized sovereign, and island groups that several states claim, count for no unit.** *Sources:* UN, ISO, World Bank and Natural Earth for Western Sahara. Factbook for the Spratly and Paracel islands. *How common:* majority. *Split:* the Factbook merges Western Sahara into Morocco. Natural Earth gives the Paracels to China.
9. **The 197 countries are Quizebra's country list** (193 UN members plus the Vatican, Palestine, Kosovo and Taiwan); the rules above decide which areas are counted in them, not which countries are listed. *Sources:* ISO, Factbook and Natural Earth list Taiwan separately. The World Bank, Factbook and Natural Earth list Kosovo separately. *How common:* common. *Split:* the UN treats Taiwan as part of China. Palestine's coastline is the Gaza coast only.

## Mapping

"Out" means the area is counted in none of the 197 countries; it keeps its own row in the areas file and counts toward the world total. The last column says what differs from the input maps. NE means Natural Earth's default admin-0 layer.

| # | Area | Counted in | Rule | Note on the inputs |
|---|---|---|---|---|
| 1 | Caspian Sea shore (Kazakhstan, Azerbaijan, Turkmenistan, Russia, Iran) | Not coastline (shore listed separately) | 1 | Water enclosed by land is not sea; islands in it are dropped |
| 2 | Aral Sea, Dead Sea, Sea of Galilee, other lakes | Not coastline | 1 | None |
| 3 | Black Sea, Sea of Azov, Baltic, fjords, estuaries, open lagoons | Coastline | 1, 2 | None |
| 4 | French Guiana, Guadeloupe, Martinique, Reunion, Mayotte | France | 4 | None |
| 5 | Saint Martin, Saint Barthelemy, Saint Pierre and Miquelon, French Polynesia, New Caledonia, Wallis and Futuna, French Southern Lands, Clipperton | Out | 5 | None |
| 6 | Greenland, Faroe Islands | Out | 5 | None |
| 7 | Svalbard, Jan Mayen | Norway | 4 | Own area row, counted in Norway |
| 8 | Bouvet Island | Out | 5 | Own area (NE map units) |
| 9 | Aland Islands | Finland | 4 | Own area row, counted in Finland |
| 10 | Caribbean Netherlands (Bonaire, Sint Eustatius, Saba) | Netherlands | 4 | None |
| 11 | Aruba, Curacao, Sint Maarten | Out | 5 | None |
| 12 | Azores, Madeira | Portugal | 4 | None |
| 13 | Canary Islands, Ceuta, Melilla | Spain | 4 | None |
| 14 | Gibraltar, Falklands, Bermuda, Cayman and other British territories; Jersey, Guernsey, Isle of Man | Out | 5 | None |
| 15 | Puerto Rico, Guam, US Virgin Islands, American Samoa, Northern Marianas, US Minor Outlying Islands | Out | 5 | None |
| 16 | Hawaii, Alaska | United States | 4 | None |
| 17 | Hong Kong, Macau | Out | 5 | None |
| 18 | Cook Islands, Niue | Out | 5 | None |
| 19 | Tokelau | Out | 5 | Own area (NE map units) |
| 20 | Norfolk, Christmas, Cocos, Heard and McDonald, Coral Sea, Ashmore and Cartier | Out | 5 | None |
| 21 | Galapagos, Easter Island, Andaman and Nicobar, Socotra, Zanzibar | Ecuador, Chile, India, Yemen, Tanzania | 4 | None |
| 22 | Crimea and Sevastopol | Ukraine | 6 | Cut from NE's Russia, own area row counted in Ukraine |
| 23 | Occupied Donetsk, Luhansk, Zaporizhzhia, Kherson | Ukraine | 6 | None (NE already Ukraine) |
| 24 | Western Sahara | Out (not Morocco) | 8 | The part NE draws inside Morocco joins the Western Sahara area |
| 25 | Somaliland | Somalia | 6 | Own area row, counted in Somalia |
| 26 | Northern Cyprus | Cyprus | 6 | Own area row, counted in Cyprus (also the UN buffer zone) |
| 27 | Abkhazia | Georgia | 6 | Inside NE's Georgia |
| 28 | Gaza Strip | Palestine | 9 | None |
| 29 | Golan Heights | Syria (no sea coast) | 6 | NE shows Israel. No coastline effect |
| 30 | Hala'ib Triangle | Egypt | 7 | None |
| 31 | Southern Kuril Islands | Russia | 7 | None |
| 32 | Essequibo | Guyana | 7 | None |
| 33 | Spratly Islands | Out | 8 | Own area; islets in the overlapping-claim zone south of 12.5 N |
| 34 | Paracel Islands | Out | 8 | Own area (NE map units); islets in the South China Sea overlapping-claim zone north of 12.5 N |
| 35 | Taiwan (with Penghu, Kinmen, Matsu) | Taiwan | 9 | None |
| 36 | Kosovo, South Ossetia, Transnistria, Kashmir, Nagorno-Karabakh, Bir Tawil | No sea coast, no effect | 6, 7 | None |

Also decided: Guantanamo Bay counts in Cuba and Baikonur in Kazakhstan (leased territory); the British sovereign base areas Akrotiri and Dhekelia count in none; the Chagos Archipelago stays the British Indian Ocean Territory, counted in none, because the UK-Mauritius treaty of 2025 is not in force (as of December 2026). Islands far from any land border are assigned by the Marine Regions zone they lie in (union of country boundaries and EEZs, version 4); joint and overlapping-claim zones fall back to the nearest area.

## Decisions taken

1. **Caspian Sea:** not sea. Kazakhstan, Azerbaijan and Turkmenistan are landlocked; the Caspian shore of every country is listed in its own column (caspian_shore_km).
2. **Svalbard and Jan Mayen:** counted in Norway, as in Norway's own statistics.
3. **Paracel Islands:** their own area, counted in no country, as in the Factbook.
4. **Western Sahara:** its own area with its own row in the areas file, counted in no country.
5. **Landlocked countries:** shown with 0 km.
6. **Cells shared by several areas:** split by each area's share of the coast in the cell, so that areas add up to the world total.

## Conclusion

Three repeatable tests replace dozens of judgment calls. Two shortcuts fail on real cases: "own ISO code means separate" breaks on the French overseas regions, and "Natural Earth as it ships" breaks on Crimea, Somaliland and the Caspian. Each test is the majority practice of the UN, ISO, the World Bank and the Factbook, and each departure from a source is named above. The CIA Factbook is itself the outlier on the largest disputed case, Western Sahara.
