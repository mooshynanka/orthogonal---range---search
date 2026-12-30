# Plan prezentacji: przeszukiwanie obszarów ortogonalnych

Temat 10: quadtree oraz kd-drzewa. Każdy opowiada o swojej strukturze, porównanie wspólnie.

## 1. Problem

- Dane: zbiór punktów P na płaszczyźnie. Zapytanie: x1, x2, y1, y2.
- Szukamy punktów q, dla których x1 ≤ qx ≤ x2 i y1 ≤ qy ≤ y2.
- Sprawdzenie wszystkich punktów kosztuje O(n) przy każdym zapytaniu.
- Pomysł: raz zbudować drzewo prostokątów, a potem odrzucać lub brać całe prostokąty naraz.

## 2. Kd-drzewo (kolega)

- Dzielimy punkty **medianą**, na przemian po x i po y.
- W każdej połowie jest tyle samo punktów (±1), więc głębokość to O(log n).
- Pokaz: `python3 ai_demo.py kd`, pierwsze okno.

## 3. Quadtree (ja)

- Dzielimy **prostokąt w środku** na cztery ćwiartki: SW, SE, NW, NE.
- Kończymy, gdy w prostokącie jest najwyżej `max_capacity` unikalnych punktów.
- Punkt na linii podziału należy do lewej lub dolnej ćwiartki.
- Punkty są w jednej liście, a węzeł pamięta tylko przedział `[start, end)`.
- Pokaz: `python3 ai_demo.py quad`, pierwsze okno.

## 4. Zapytanie

Dla każdego węzła porównujemy jego prostokąt z zapytaniem:

| Prostokąt węzła | Co robimy |
|---|---|
| rozłączny z zapytaniem | odcinamy całe poddrzewo |
| cały w zapytaniu | bierzemy wszystkie punkty |
| przecina zapytanie, ma dzieci | schodzimy do dzieci |
| przecina zapytanie, jest liściem | sprawdzamy jego punkty |

Pokaz: drugie okno w obu demach. Punkty i zapytanie są te same, oba drzewa znajdują 5 punktów.
Kd-drzewo odwiedza 11 z 23 węzłów, quadtree 9 z 21.

## 5. Złożoność

n – liczba punktów, k – rozmiar wyniku, d – głębokość quadtree.

| | Kd-drzewo | Quadtree |
|---|---|---|
| Głębokość | O(log n) | zależy od rozkładu, d ≤ log(D/c) + 1 dla `max_capacity = 1` |
| Budowa | O(n log n) | O((d + 1)·n) |
| Pamięć | O(n) | O((d + 1)·n) |
| Zapytanie, przypadek pesymistyczny | O(√n + k) | trzeba odwiedzić nawet całe drzewo |

D – przekątna początkowego prostokąta, c – najmniejsza odległość między różnymi punktami.
Dla punktów rozłożonych równomiernie wykład podaje budowę quadtree w O(n log n).

## 6. Wyniki pomiarów

Wykresy tworzy `python3 ai_analysis.py`. Czasy zależą od komputera, ważne są proporcje.

### Czas

![Czas budowy i zapytania](wykresy/ai_1_czasy.png)

- Quadtree buduje się około 2 razy szybciej: środek prostokąta to jedno dzielenie, a mediany trzeba szukać.
- Zapytania o około 50 punktów są w quadtree o 20–30% wolniejsze.

### Kształt drzewa

![Liczba węzłów i głębokość](wykresy/ai_2_ksztalt.png)

- Kd-drzewo wygląda tak samo dla każdego rozkładu: 40 tys. węzłów, głębokość 15.
- Głębokość quadtree rośnie od 17 (jednostajne) do 35 (jeden punkt odstający).
- Dla punktów na przekątnej quadtree ma prawie 3 razy więcej węzłów, bo tworzy dużo pustych liści.

### Trudne zapytanie

![Odwiedzone węzły dla wąskiego paska](wykresy/ai_3_pasek.png)

- Bardzo wąski pasek nie zawiera żadnego punktu, a mimo to przecina wiele prostokątów.
- Czterokrotnie więcej punktów daje dwa razy więcej odwiedzonych węzłów, czyli wzrost jak √n.

### Pojemność liścia

![Wpływ max_capacity](wykresy/ai_4_pojemnosc.png)

- `max_capacity = 8` zamiast 1 daje 9 razy mniej węzłów i zapytania szybsze o około 40%.
- Powyżej 8 zysk w czasie zapytania jest już mały.

## 7. Wnioski

- **Kd-drzewo**: gwarantowana głębokość i czas zapytania, niezależnie od danych.
- **Quadtree**: prostsze i szybsze w budowie, dobre dla w miarę równomiernych punktów.
- Dla danych o nieznanym rozkładzie bezpieczniejsze jest kd-drzewo.

## Możliwe pytania

**Wykład podaje dla quadtree zapytanie w O(log n + k). Skąd u was √n?**
To oszacowanie nie obejmuje długich i wąskich zapytań. Taki pasek przecina około √n prostokątów, nawet gdy punkty są rozłożone równomiernie, a drzewo jest płytkie.

**Co z powtarzającymi się punktami?**
Liczymy punkty unikalne, więc duplikaty trafiają do jednego liścia i nie powodują nieskończonego podziału.

**Dlaczego początkowy obszar to prostokąt, a u de Berga kwadrat?**
Tak jest na wykładzie. Algorytm się nie zmienia, a oba drzewa startują z tego samego obszaru.

**Skąd wiadomo, że wyniki są poprawne?**
`compare.py` sprawdza, że oba drzewa zwracają te same punkty dla każdego zapytania.

## Źródła

- Wykład „Wyszukiwanie geometryczne”: slajdy 15–21 (quadtree) i kolejne (kd-drzewa).
- M. de Berg i in., *Computational Geometry*: rozdział 5 (kd-drzewa) i 14 (quadtree).
