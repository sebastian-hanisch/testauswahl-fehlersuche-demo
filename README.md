# Abdecken ist nicht Unterscheiden – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-testauswahl-fehlersuche-demo.streamlit.app/)**

Demo der Reihe „Alles abgedeckt, und dann?“ (Kombinatorik: Suchen und Überdecken) in der Konzepte-Sammlung der Website „Sebastian Hanisch – Operations Research und Machine Learning“.
Die Leitfrage der Reihe: Wenig auswählen, sodass alles abgedeckt ist – wie nah ist man am Optimum, woher weiß man das, und was ist die Auswahl wert?
Vorgänger ist [Paarweises Testen](https://github.com/sebastian-hanisch/paarweises-testen-demo): Ein Testplan dort deckt jede Kombination ab. Welche Stelle ein gescheiterter Test getroffen hat, sagt Abdeckung nicht. Diese Demo untersucht das an erfundenen Programmen, nur im Modell.
Geschwister ist [Die kleinste Erklärung ist nicht die wahre](https://github.com/sebastian-hanisch/kleinste-erklaerung-demo) (aus Mischtests zurückschließen).

## Warum dieses Problem

Wer jede Codestelle mindestens einmal ausführt (nicht „genau einmal“), hat noch nicht dafür gesorgt, dass sich ein Fehler eingrenzen lässt: Zwei Stellen, die von genau denselben Tests ausgeführt werden, kann kein Ausgang dieser Tests unterscheiden. Verlangt man zusätzlich, dass jedes trennbare Stellenpaar (Klassenpaar) von einem Test getrennt wird, entsteht das Testmengenproblem (englisch test set problem), eine Mengenüberdeckung, deren Elemente auch die Paare sind. Die Kernfrage: Findet man den Fehler damit schneller?

## Kernbotschaft

**Jede Codestelle einmal auszuführen genügt nicht, um einen Fehler einzugrenzen: Bei der kleinsten solchen Testauswahl, die der Löser nannte, lag die fehlerhafte Klasse in erfundenen Programmen (jede Klasse gleich oft als Fehlerstelle) im Mittel in einer Gruppe von 2,3 bis 9,3 Stellenklassen, die kein Ergebnis dieser Tests trennen kann (die am besten trennende gleich kleine: 2,0 bis 7,8). Tests, die jedes Klassenpaar trennen, beseitigen diese Gruppen. Wie viel das bei zufällig bestehenden Tests bringt, hängt davon ab, was man zählt und wogegen. Verglichen mit gleich vielen anders gewählten Tests, den Gegner für jedes Maß eigens gewählt, stand der Fehler 16 bis 27 Punkte öfter allein auf Platz 1; bis zum Fehler musste man aber im Mittel nur 0,01 bis 0,32 Klassen weniger prüfen (der dafür gewählte Gegner prüfte im Mittel 2,7 bis 3,1 Klassen; die Ersparnis sind 0,3 bis 11 % davon).**

Gemessen bei genau einem Fehler, 30 % zufällig bestehenden Tests (q = 0,3), Ochiai, je Bauart 30 Programme (0 bis 29), Gegner je Maß auf eigenen Programmen (100 bis 129) gewählt. Gegen den für die geprüften Klassen gewählten Gegner betrug der Vorsprung in Bauart A schon auf diesen Programmen nur 0,01 Klassen (16-mal besser, 14-mal schlechter). Auf den Programmen 200 bis 229 lag er in Bauart A bei 0,00 Klassen (Bauart B 0,31, C 0,30). Die beiden Zahlen der Kernbotschaft haben verschiedene Gegner: Bei „allein auf Platz 1“ war es in allen drei Bauarten „verschiedenste Tests“. Gegen denselben Gegner prüft man mit der trennenden Auswahl 0,24 bis 0,49 Klassen weniger (8 bis 14 % der 2,9 bis 3,4 Klassen, die er prüft).

Leitsatz: Eine Garantie (alles trennbar) ist noch keine Ersparnis (weniger suchen).

## Modell

* **Programm** (erfunden) in drei Bauarten: A strukturierter Ablaufgraph (Folge, Wenn mit und ohne Sonst); B Zustandsgraph mit Sprüngen und Rücksprüngen (Ausführung als Irrlauf bis zum Ende); C Funktionen mit gemeinsamen Hilfsfunktionen (eine Ausführung ruft 1 bis 3 öffentliche Funktionen). Je 12 bis 40 Klassen, Vorrat aus 300 Testfällen.
* **Klasse:** Stellen, die im ganzen Vorrat von denselben Testfällen ausgeführt werden; mit diesem Vorrat nie trennbar. Gezählt wird immer in Klassen.
* **Genau ein Fehler** in einer Klasse. Ein Test, der sie ausführt, besteht mit Wahrscheinlichkeit q trotzdem; ein Test, der sie nicht ausführt, scheitert nie (außer im Experiment mit Fehlalarmen).
* **Maße** (in dieser Reihenfolge): **geprüfte Klassen bis zum Fehler** (Rang, Gleichstände gemittelt; ohne gescheiterten Test (K + 1)/2) ist das Hauptmaß; **Trefferchance** beim Griff unter die höchsten Ochiai-Werte (ohne gescheiterten Test 1/K); **allein auf Platz 1** – dieses Maß zählt jeden Gleichstand als Fehlschlag und begünstigt Auswahlen, die Gleichstände von vornherein ausschließen; es steht hier nie ohne die geprüften Klassen.
* Alle Maße sind über jede Klasse als Fehlerstelle gemittelt und bei den kleinen Auswahlen **exakt** über alle Ausgangsmuster gerechnet.

Die Formeln stehen im Expander „📐 Mathematische Formulierung“ der App.

## Methodik

| Auswahl | Was sie tut |
|---|---|
| kleinste Überdeckung | jede Klasse mindestens einmal, kleinste Zahl (HiGHS, relative Lücke 0) |
| am besten trennende gleich kleine | gleich viele Testfälle, möglichst viele getrennte Klassenpaare |
| kleinste trennende Auswahl | Testmengenproblem mit HiGHS; Knotenbudget in der Messung 20.000, in der App 1.000 |
| gierig trennend | immer der Test mit den meisten offenen Anforderungen; nicht bewiesen kleinste |
| fünf Gegner gleicher Größe wie die trennende | kleinste Überdeckung + Zufallstests; kleinste Überdeckung + seltenste Klassen mehrfach; zusätzliche Abdeckung mit Neustart; verschiedenste Tests; zweifach abdecken (exakt mit HiGHS) |

Der Gegner wird **je Maß** auf den Programmen 100 bis 129 gewählt und auf 0 bis 29 (und frischen 200 bis 229) gemessen. Gewürfelte Gleichstände der Regeln: Mittel über 10 Auswahlen. Zufall nur über SplitMix64; die Tabellen sind vorgerechnet (`tfs_tabellen.json`, `tools/tfs_make_tables.py --check`).

## Befunde (gemessen, keine Behauptungen)

Je Bauart 30 Programme; A, B, C in dieser Reihenfolge. `tests/test_claims.py` rechnet die Zahlen aus den eingefrorenen Tabellen nach; nicht jede wird dabei mit dem Wortlaut dieser README verglichen.

| Frage | Befund |
|---|---|
| Wie groß sind die Gruppen bei der kleinsten Überdeckung? | Wahl des Lösers: Die fehlerhafte Klasse (jede gleich oft angenommen) liegt im Mittel in einer Gruppe von 2,33 / 9,28 / 5,19 Klassen mit gleicher Spalte (4,67 / 1,87 / 2,83 Testfälle, im Mittel 18,4 / 19,6 / 22,2 Klassen je Programm). In Bauart B besteht die kleinste Überdeckung in 4 von 30 Programmen aus einem einzigen Test; dort bilden alle Klassen eine Gruppe. Die am besten trennende gleich kleine: 2,04 / 7,83 / 4,42 (in allen 90 Programmen bewiesen). |
| Und bei der trennenden Auswahl? | 1,00 (per Konstruktion; im Mittel 6,60 / 5,33 / 6,03 Testfälle). Alle 270 kleinsten trennenden Auswahlen im Knotenbudget bewiesen. Ohne zufällig bestehende Tests (q = 0) steht der Fehler mit ihr per Konstruktion allein auf Platz 1, und genau eine Klasse ist zu prüfen. |
| Vorsprung gegen gleich viele anders gewählte, q = 0,3 | geprüfte Klassen weniger: 0,01 / 0,32 / 0,20 (besser/schlechter in 16/14, 30/0, 24/6 von 30 Programmen); Trefferchance: +6,4 / +10,5 / +14,3 Punkte; allein auf Platz 1: +16,2 / +20,7 / +26,8 Punkte (in allen 30 Programmen besser, auch gegen den je Programm besten der fünf Gegner) |
| Gegen den je Programm besten Gegner (im Rückblick) | geprüfte Klassen weniger: −0,03 / 0,30 / 0,09; allein auf Platz 1: +13,0 / +20,6 / +24,7 Punkte |
| Frische Programme 200 bis 229, q = 0,3 | geprüfte Klassen weniger: 0,00 / 0,31 / 0,30; Trefferchance +5,6 / +10,4 / +15,9; allein auf Platz 1 +14,1 / +20,6 / +28,7 Punkte |
| Abhängig von q (geprüfte Klassen weniger, Programme 0 bis 29) | q = 0: 0,25 / 0,34 / 0,50; q = 0,1: 0,15 / 0,34 / 0,44; q = 0,3: 0,01 / 0,32 / 0,20; q = 0,5: −0,08 / 0,30 / 0,04. In Bauart A ist bei q = 0,5 die trennende Auswahl in 24 von 30 Programmen schlechter. |
| Welcher Gegner ist der stärkste? (q = 0,3) | hängt am Maß: bei geprüften Klassen „zweifach abdecken“ (A), „verschiedenste Tests“ (B), „kleinste + seltenste mehrfach“ (C); bei Trefferchance und allein auf Platz 1 in allen drei Bauarten „verschiedenste Tests“ |
| Nur zur Einordnung: unter den ersten 3 geprüften (q = 0,3) | trennend 82,3 % / 78,9 % / 79,1 %; der beste Gegner 82,2 % / 74,0 % / 72,9 % |
| Andere Größe: gierig trennend | braucht mehr Testfälle (7,08 / 6,28 / 7,20) und prüft bei q = 0,3 weniger Klassen (2,54 / 2,34 / 2,54 gegen 2,69 / 2,73 / 2,88). Das ist kein Vergleich bei gleicher Größe und sagt nicht, welche Bauweise bei gleich vielen Tests weniger prüfen lässt. |
| Gleich kleine trennende Auswahlen (10 vertauschte Spaltenreihenfolgen) | geprüfte Klassen je Programm im Mittel zwischen 2,60 und 2,76 (A), 2,64 und 2,80 (B), 2,79 und 3,02 (C): Diese Spannen (0,16 / 0,16 / 0,23 Klassen) sind Spannen je Programm, über die Programme gemittelt. Nimmt man je Programm die Auswahl mit derselben Nummer (1 bis 10) und mittelt über die Programme, lag der Vorsprung gegen den gewählten Gegner in allen 10 Fällen zwischen 0,01 und 0,03 (A), 0,32 und 0,35 (B), 0,15 und 0,23 (C) Klassen; mit der Wahl des Lösers sind es 0,01 / 0,32 / 0,20. Allein auf Platz 1: 55,9–60,0 %, 40,7–48,5 %, 47,5–52,3 %; auch die schlechteste liegt dort in 30 / 29 / 30 Programmen über dem gewählten Gegner. 299 / 300 / 300 von je 300 Auswahlen bewiesen. |
| Formeln ohne Fehlalarme | Rangkette Naish2 ≤ Ochiai ≤ Jaccard ≤ Tarantula (Rang der Fehlerklasse): 0 Verletzungen in 3.254.400 Vergleichen. Das ist ein Satz unter drei Voraussetzungen (genau ein Fehler, nur ausführende Tests scheitern, mindestens einer scheitert); die Messung prüft den Code. |
| Keine Formel ist gegen alle die beste | Russel-Rao lag in 28.046 von 1.084.800 Ziehungen vor Naish2, Naish2 in 874.238 vor Russel-Rao |
| Mit Fehlalarmen (r = 0,02, ganzer Vorrat, q = 0,3) | geprüfte Klassen mit Naish2 2,66 / 2,57 / 1,86, mit Ochiai 1,02 / 1,00 / 1,01; Naish2 in allen 90 Programmen schlechter |
| Mit Fehlalarmen auf der kleinen trennenden Auswahl (r = 0,10) | Naish2 3,73 / 3,83 / 4,08, Ochiai 3,64 / 3,80 / 4,07: der Unterschied ist klein (Naish2 schlechter in 30 / 18 / 14 Programmen) |
| Zwei Fehler, q = 0,3 (bis zum ersten Fehler) | Ob der Vorsprung in geprüften Klassen mit zwei Fehlern kleiner wird, hängt am Gegner (Tabelle darunter). Gegen „verschiedenste Tests“ sank er: 0,24 → 0,02 (A), 0,32 → 0,15 (B), 0,49 → 0,27 (C); gegen „kleinste + seltenste mehrfach“ stieg er: 0,03 → 0,15, 0,81 → 1,31, 0,20 → 0,61. Beim Anteil „beide echt vorn“ ist in B „verschiedenste Tests“ besser als die trennende Auswahl (2,8 % gegen 2,1 %). |
| Zwei Fehler, sicher scheiternde Tests | Ein Muster, das keine andere Fehlermenge mit einer oder zwei Klassen erzeugt, hatten mit der trennenden Auswahl 22,2 % / 1,9 % / 6,6 % der Paare (ganzer Vorrat: 77,6 % / 67,6 % / 90,4 %). 18,4 % / 19,1 % / 9,1 % der gezogenen Paare sind verschachtelt: bei q = 0 kann keine Testauswahl sie vom einzelnen Fehler unterscheiden. |

**Ob zwei Fehler den Vorsprung verkleinern, hängt am Gegner:** Gegen „verschiedenste Tests“ wurde er in allen drei Bauarten kleiner, gegen „kleinste Überdeckung + seltenste mehrfach“ und „zusätzliche Abdeckung mit Neustart“ in allen drei Bauarten größer. Mit zwei Fehlern prüfte unter diesen drei Gegnern in allen drei Bauarten „verschiedenste Tests“ am wenigsten (so im Rückblick auf denselben Programmen bestimmt); mit einem Fehler waren für die geprüften Klassen gewählt: „zweifach abdecken (exakt)“ (A), „verschiedenste Tests“ (B), „kleinste Überdeckung + seltenste mehrfach“ (C). „Zweifach abdecken“ und „kleinste Überdeckung + Zufallstests“ sind mit zwei Fehlern nicht gemessen.

| Gegner gleicher Größe (geprüfte Klassen weniger: ein Fehler → zwei Fehler; in Klammern besser / schlechter mit zwei Fehlern) | Bauart A | Bauart B | Bauart C |
|---|---|---|---|
| verschiedenste Tests | 0,24 → 0,02 (21/9) | 0,32 → 0,15 (22/8) | 0,49 → 0,27 (29/1) |
| kleinste Überdeckung + seltenste mehrfach | 0,03 → 0,15 (28/2) | 0,81 → 1,31 (30/0) | 0,20 → 0,61 (29/1) |
| zusätzliche Abdeckung mit Neustart | 0,15 → 0,17 (29/1) | 0,94 → 1,41 (30/0) | 0,28 → 0,69 (30/0) |

Mit einem Fehler ist über alle Klassen gemittelt, mit zwei Fehlern über je bis 60 Klassenpaare je Programm.

**Das Maß belohnt die Bauart.** Dieselben Läufe sehen je nach Zählweise sehr verschieden aus. Gegen **denselben Gegner** „verschiedenste Tests“ (bei Trefferchance und „allein auf Platz 1“ in allen drei Bauarten der gewählte) steht der Fehler mit der trennenden Auswahl 16 bis 27 Punkte öfter allein auf Platz 1, und man prüft 0,24 / 0,32 / 0,49 Klassen weniger (A / B / C), das sind 8 / 11 / 14 % dessen, was dieser Gegner prüft. Gegen die für die geprüften Klassen gewählten Gegner („zweifach abdecken“ in A, „verschiedenste Tests“ in B, „kleinste + seltenste mehrfach“ in C) bleiben 0,01 / 0,32 / 0,20 Klassen (0,3 / 10,6 / 6,6 %), also in A fast nichts, in B rund 11 % weniger Suche; „allein auf Platz 1“ bleibt auch gegen sie groß (21,4 / 20,7 / 29,1 Punkte öfter, gegen dieselben Gegner wie die geprüften Klassen). Bei sicher scheiternden Tests (q = 0) hat die trennende Auswahl per Konstruktion keine Gleichstände ganz oben; dort belohnt „allein auf Platz 1“ ihre Bauart: Der Fehler stand mit „verschiedenste Tests“ nur in 43,7 bis 72,0 % der Fälle allein auf Platz 1; zu prüfen waren im Mittel trotzdem nur 1,34 bis 1,50 Klassen (trennend: 1,00).

**Beispielszenarien** (je der kleinste Programm-Seed mit dem Merkmal, also danach ausgewählt): „Trennend, ein Fehler“, „Alles abgedeckt, wenig eingegrenzt“ (die fehlerhafte Klasse teilt Platz 1 mit 17 Klassen gleicher Spalte), „Gleich viele, anders gewählt“ (gierig trennend gegen „verschiedenste Tests“, allein auf Platz 1: 59,3 % gegen 38,7 %, geprüfte Klassen 2,50 gegen 2,46), „Fehlalarm kippt die Formel“, „Zwei Fehler wie einer“, „Verschachtelte Fehler“.

## Befunde und Korrekturen gegenüber früheren Rechnungen

Eine frühere Rechnung (nicht im Repo) mit anderem Zufallsgenerator und Zufallsausgängen durch Ziehen gab teils andere Zahlen; hier gelten die neu gemessenen, bei den kleinen Auswahlen exakt gerechneten:

* Ein früher genannter großer Abstand bei „allein auf Platz 1“ verglich gegen einen schwächeren Gegner und in einem Maß, das die Bauart belohnt: Gegen den je Maß gewählten Gegner bleiben bei „allein auf Platz 1“ 16 bis 27 Punkte, bei den geprüften Klassen nur 0,01 bis 0,32 Klassen. Die Gegner dieser zwei Zahlen sind verschieden; gegen „verschiedenste Tests“ allein sind es bei den geprüften Klassen 0,24 bis 0,49.
* In Bauart A ist der Unterschied in den geprüften Klassen schon auf den Programmen 0 bis 29 praktisch null; früher sah es dort nach einem kleinen Vorteil aus.
* Zu „Naish2 wird nie übertroffen“: Dass Naish2 beim Rang der Fehlerklasse ohne Fehlalarme nicht hinter Ochiai, Jaccard und Tarantula liegt, ist keine Messung, sondern folgt aus dem Fehlermodell (siehe Rangsatz); Russel-Rao kann auch dann vor Naish2 liegen. Mit Fehlalarmen gilt der Satz nicht mehr: Auf dem ganzen Vorrat und bei 40 Zufallstests lag Naish2 bei r = 0,02 und 0,10 im Mittel in allen drei Bauarten hinter Ochiai, auf der kleinsten trennenden Auswahl bei r = 0,02 noch davor, bei r = 0,10 knapp dahinter (geprüfte Klassen).
* Ob mehr getrennte Paare besser sind, hängt bei zufällig bestehenden Tests ebenfalls am Maß: Im kleinen Handbeispiel (q = 0,3) steht der Fehler bei der Überdeckung mit mehr offenen Paaren öfter allein auf Platz 1 (23,8 % gegen 14,0 %), man prüft mit ihr aber im Mittel mehr Klassen (2,10 gegen 2,01).

## ⚠️ Annahmen, Grenzen und bekannte Probleme

**Annahmen:** erfundene Programme dreier Bauarten mit 12 bis 40 Klassen und einem Vorrat von 300 zufälligen Ausführungen; genau ein Fehler (außer im Experiment mit zwei), in einer gleichverteilt gewählten Klasse; nur Tests, die ihn ausführen, scheitern (außer im Experiment mit Fehlalarmen); Ausgänge je Test unabhängig; die Abdeckung jedes Tests ist vorab bekannt.

**Grenzen:** Keine Aussage über echte Programme, Fehler oder Testsuiten. „Allein auf Platz 1“ heißt nicht „gefunden und behoben“. Auslassungsfehler (fehlender Code) kommen nicht vor. Die Wahl der drei Bauarten ist eine Entscheidung dieser Demo.

**Bekannte Probleme und Unsicherheiten:** Die Maße über viele Programme sind Mittel über 30 erfundene Programme je Bauart, kein Nachweis für andere. Die kleinste trennende Auswahl wird mit Knotenbudget gesucht; ohne Beweis heißt sie „beste gefundene“. Welche von mehreren gleich kleinen Auswahlen HiGHS nennt, kann je nach Version verschieden sein. HiGHS schreibt bei diesen Aufgaben gelegentlich eine Meldung auf die Standardausgabe; ihre Ursache ist nicht untersucht. An kleinen Aufgaben vergleichen die Orakel-Tests die Ergebnisse des Lösers mit allen Teilmengen.

## Ehrliche Grenzen

* Spektrumbasierte Fehlerlokalisierung, das Testmengenproblem und die Wirkung verkleinerter Testmengen sind bekannte Themen. S. Yoo, X. Xie, F.-C. Kuo, T. Y. Chen und M. Harman (Forschungsbericht RN/14/14, https://coinse.github.io/publications/pdfs/Yoo2014fv.pdf, in Auszügen gelesen) beweisen unter ihren Voraussetzungen, dass es keine Verdachtsformel gibt, die allen anderen nie unterlegen ist. Nach ihrer Darstellung haben X. Xie, T. Y. Chen, F.-C. Kuo und B. Xu (ACM TOSEM 22(4), 2013; zitiert nach Yoo u. a.) außerdem eine Rangordnung unter 30 Formeln bewiesen; die Demo beansprucht ihre Kette nicht als eigenen Fund. Auch die Gruppen gleicher Spalte sind bekannt: B. Baudry, F. Fleurey und Y. Le Traon (*Improving Test Suites for Efficient Fault Localization*, ICSE 2006, https://inria.hal.science/inria-00542783) nennen Anweisungen, die dieselben Testfälle ausführen, „dynamic basic block“ und wollen die Testmenge so wählen, dass möglichst viele solcher Gruppen entstehen. Eigen sind die Zahlen auf diesen erfundenen Programmen.
* Die Gegner und die trennende Auswahl kennen die Abdeckung jedes Testfalls vorab.
* Der Vorsprung hängt am Maß, an q und an der Bauart; er ist nicht als allgemeine Aussage über „trennende Tests“ zu lesen.

## Bewusst nicht umgesetzt

* **Reihenfolge statt Auswahl** (Min-Sum Set Cover): eine andere Zielgröße. U. Feige, L. Lovász, P. Tetali zeigen, dass die gierige Reihenfolge höchstens um den Faktor 4 schlechter ist als die beste (ungewichtet, ein Schritt je Menge; gelesen: Kurzfassung, Einleitung und Beweis der oberen Schranke, https://tetali.math.gatech.edu/PUBLIS/mssc_final.pdf).
* **Der nächste Test nach den bisherigen Ergebnissen:** siehe [Diagnose als Testfolge](https://github.com/sebastian-hanisch/diagnose-testfolge-demo).
* **Frei entworfene Prüfungen** wie bei Fehler-korrigierenden Codes, mit denen die untere Schranke erreichbar ist: siehe [Codes als Fragestrategie](https://github.com/sebastian-hanisch/codes-strategie-demo).
* **Locating und Detecting Arrays:** Testpläne, aus deren Ergebnissen sich fehlerhafte Wertekombinationen finden lassen, wenn Zahl und Größe der Kombinationen beschränkt sind, also das Gegenstück für Kombinationen statt Codestellen (C. J. Colbourn, D. W. McClary, *Locating and Detecting Arrays for Interaction Faults*, https://drops.dagstuhl.de/entities/document/10.4230/DagSemProc.09281.3; gelesen: Kurzfassung und Anfang der Einleitung). Hier nicht umgesetzt.
* Keine Auswahl, die Fehlerpaare trennt, und nichts zu drei oder mehr Fehlern.
* Zwei Fehler nur mit Ochiai.

## Tests

`python -m pytest tests/ -q` – 198 Tests.

* **Kern:** jede Einheit an Mini-Instanzen von Hand, darunter ein Programm mit sechs Pfaden und exakten Brüchen (`tests/test_algorithm.py`).
* **Orakel** (`tests/test_oracle_unterscheiden.py`): kleinste, trennende, beste Überdeckung und „zweifach“ gegen alle Teilmengen; die Maße gegen eine Aufzählung mit Brüchen (ein und zwei Fehler); die Formelwerte gegen exakte Brüche; der Rangsatz für alle Zähler bis 20; Gegenbeispiele mit Fehlalarm und mit Russel-Rao; gleiche Spalten, Umnummerieren, zusätzliche Tests; die untere Schranke.
* **Zahlen:** `tests/test_claims.py` rechnet die Zahlen dieser README aus den eingefrorenen Tabellen nach (ein Teil wird mit dem Wortlaut verglichen, der Rest mit im Test festgehaltenen Werten). `tools/tfs_make_tables.py --check` rechnet je Bauart ein Programm nach: heuristische Auswahlen und alle Maße exakt, vom Löser gewählte Auswahlen auf Größe und Eigenschaft (ein Test tut dasselbe für Bauart A).
* **Oberfläche:** AppTest-Rauchtest, Eckfälle, jedes Beispielszenario mit seinen Verdikt-Zeilen, die Suche der Szenarien, Layout, Footer, PDF, Permalink. Ein Test stellt sicher, dass jede Zeile dieser README, die „allein auf Platz 1“ nennt, in derselben Zeile auch Klassen, geprüfte Klassen oder den Rang nennt.
* Kein Test hängt an Laufzeit oder Zeitlimit.

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App mit fünf Experimenten |
| `tfs_programs.py` | drei Bauarten erfundener Programme, Vorrat und Klassen |
| `tfs_select.py` | Anforderungszeilen, gierig trennend, Gegner |
| `tfs_solver.py` | Auswahlaufgaben mit HiGHS und Knotenbudget samt Status |
| `tfs_localize.py` | Zähler, Verdachtsformeln, Rang, die vier Maße exakt, Gruppen |
| `tfs_faults.py` | zufällige Ausgänge, Fehlalarme, zwei Fehler, gleiche Muster |
| `tfs_measure.py` | Messungen je Programm, Gegnerwahl |
| `tfs_evaluation.py` | Auswertung für die App, Tabellenzugriff, Verdikte, Szenariosuche, Zeitmessung |
| `tfs_texts.py` | Texte und Tabellen der App (Zahlen aus den eingefrorenen Tabellen) |
| `tfs_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `tfs_pdf_export.py` | PDF eines Laufs |
| `tfs_constants.py` | Regler-Grenzen, Auswahlen, Farben, Beispielszenarien |
| `tfs_presets.py` | Permalink, Beispielszenarien, Zufalls-Seeds |
| `tfs_layout.py` | Fester Kopf (Stylesheet) |
| `tfs_rng.py` | SplitMix64 (Kopie aus dem Website-Repo, mit Kopier-Test) |
| `modul_frisch.py` | lädt geänderte Hilfsmodule nach einem Update neu |
| `tfs_tabellen.json` | eingefrorene Messungen |
| `tools/tfs_make_tables.py` | Erzeuger (fortsetzbar je Programm) mit `--check`, Szenariosuche, Zeitmessung |
| `requirements-dev.txt` | Laufzeit plus pytest |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt) |
| `tests/` | Mini-Instanzen, Orakel, Zahlen, Verdikte, Beispielszenarien, Oberfläche, Kopien |

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy, SciPy (HiGHS) und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
