# Pictures converted from public-domain images

Most bundled pictures are drawn in `Tools/make-pictures.py`. The twenty below were
converted from photographs and paintings instead, so they can be much larger and
use many more colors than anything drawn by hand.

Every source is in the **public domain**: a work of the U.S. government, a
painting whose artist died long ago, or a photo its photographer released. Each
was checked on Wikimedia Commons on 2026-11-29 (license "Public domain",
copyrighted: false). Images under any license, Creative Commons included, are not
used.

| Picture | File | Original | Public domain because | Source |
|---|---|---|---|---|
| Blue Horse | `puzzle-blue-horse.json` | Franz Marc, *Blue Horse I* (1911) | artist died 1916 | [Commons](https://commons.wikimedia.org/wiki/File:Marc,_Franz_-_Blue_Horse_I_-_Google_Art_Project.jpg) |
| Tiger | `puzzle-tiger.json` | Franz Marc, *The Tiger* (1912) | artist died 1916 | [Commons](https://commons.wikimedia.org/wiki/File:Marc,_Franz_-_The_Tiger_-_Google_Art_Project.jpg) |
| Yellow Cow | `puzzle-yellow-cow.json` | Franz Marc, *The Yellow Cow* (1911) | artist died 1916 | [Commons](https://commons.wikimedia.org/wiki/File:Franz_Marc-The_Yellow_Cow-1911.jpg) |
| Monarch | `puzzle-monarch.json` | Monarch butterfly on a cup plant flower | U.S. Fish and Wildlife Service photo | [Commons](https://commons.wikimedia.org/wiki/File:Monarch_Butterfly_on_Cup_Plant_Flower_(50250971013).jpg) |
| Tree Frog | `puzzle-tree-frog.json` | Red-eyed tree frog, photo by Carey James Balboa | released by the photographer | [Commons](https://commons.wikimedia.org/wiki/File:Red_eyed_tree_frog_edit2.jpg) |
| The Great Wave | `puzzle-great-wave.json` | Katsushika Hokusai, *The Great Wave off Kanagawa* (c. 1831) | artist died 1849 | [Commons](https://commons.wikimedia.org/wiki/File:Tsunami_by_hokusai_19th_century.jpg) |
| Clownfish | `puzzle-clownfish.json` | Common clownfish, photo by Jan Derk | released by the photographer | [Commons](https://commons.wikimedia.org/wiki/File:Common_clownfish.jpg) |
| Planet Earth | `puzzle-earth.json` | *Blue Marble*, western hemisphere | NASA image | [Commons](https://commons.wikimedia.org/wiki/File:Earth_Western_Hemisphere.jpg) |
| Jupiter | `puzzle-jupiter.json` | Jupiter seen by the Hubble Space Telescope | NASA / ESA image | [Commons](https://commons.wikimedia.org/wiki/File:Jupiter_and_its_shrunken_Great_Red_Spot.jpg) |
| Spacewalk | `puzzle-spacewalk.json` | Bruce McCandless II flying free of the shuttle (1984) | NASA photo | [Commons](https://commons.wikimedia.org/wiki/File:Bruce_McCandless_II_during_EVA_in_1984.jpg) |
| Star Clouds | `puzzle-star-clouds.json` | *Pillars of Creation*, Hubble (2014) | NASA / ESA image | [Commons](https://commons.wikimedia.org/wiki/File:Pillars_of_creation_2014_HST_WFC3-UVIS_full-res_denoised.jpg) |
| Space Shuttle | `puzzle-space-shuttle.json` | Launch of shuttle mission STS-120 (2007) | NASA photo | [Commons](https://commons.wikimedia.org/wiki/File:STS120LaunchHiRes-edit1.jpg) |
| Starry Night | `puzzle-starry-night.json` | Vincent van Gogh, *The Starry Night* (1889) | artist died 1890 | [Commons](https://commons.wikimedia.org/wiki/File:Van_Gogh_-_Starry_Night_-_Google_Art_Project.jpg) |
| Red Fuji | `puzzle-red-fuji.json` | Katsushika Hokusai, *Fine Wind, Clear Morning* (c. 1831) | artist died 1849 | [Commons](https://commons.wikimedia.org/wiki/File:Red_Fuji_southern_wind_clear_morning.jpg) |
| Northern Lights | `puzzle-northern-lights.json` | Aurora over Alaska, photo by Joshua Strang | U.S. Air Force photo | [Commons](https://commons.wikimedia.org/wiki/File:Aurora_borealis_over_Eielson_Air_Force_Base,_Alaska.jpg) |
| Rainbow Spring | `puzzle-rainbow-spring.json` | Grand Prismatic Spring, photo by Jim Peaco | U.S. National Park Service photo | [Commons](https://commons.wikimedia.org/wiki/File:Grand_prismatic_spring.jpg) |
| Café at Night | `puzzle-night-cafe.json` | Vincent van Gogh, *Café Terrace at Night* (1888) | artist died 1890 | [Commons](https://commons.wikimedia.org/wiki/File:Van_Gogh_-_Terrasse_des_Caf%C3%A9s_an_der_Place_du_Forum_in_Arles_am_Abend1.jpeg) |
| Color Circles | `puzzle-color-circles.json` | Wassily Kandinsky, *Color Study: Squares with Concentric Circles* (1913) | artist died 1944 | [Commons](https://commons.wikimedia.org/wiki/File:Vassily_Kandinsky,_1913_-_Color_Study,_Squares_with_Concentric_Circles.jpg) |
| Castle and Sun | `puzzle-castle-and-sun.json` | Paul Klee, *Castle and Sun* (1928) | artist died 1940 | [Commons](https://commons.wikimedia.org/wiki/File:Burg_und_Sonne_-_Klee.jpg) |
| Yellow Red Blue | `puzzle-yellow-red-blue.json` | Wassily Kandinsky, *Yellow-Red-Blue* (1925) | artist died 1944 | [Commons](https://commons.wikimedia.org/wiki/File:Gelb-Rot-Blau,_by_Wassily_Kandinsky,_Centre_Pompidou.jpg) |

## These files are not regenerated

The source images are not kept in the repository. Each `puzzle-*.json` above is
the picture itself and the only copy: `Tools/make-pictures.py` leaves it alone,
and nothing rebuilds it. Do not re-convert a picture that has shipped. The
conversion shares code with the app's photo importer, so its output can change,
and a changed grid no longer matches the children's saved progress.

## Adding another

1. Find an image that is in the public domain and note why.
2. Crop it to a square around the subject; the converter takes the centre square
   of whatever it is given.
3. Convert it, picking a size (cells per side, up to 64) and a color limit (up to 32):

   ```sh
   Tools/picture-tool.sh convert cropped.png \
     ColorByNumbers/Resources/Puzzles/puzzle-toucan.json toucan "Toucan" animals 56 20
   ```

4. Look at it with `Tools/picture-tool.sh sheet`. Paintings with flat, bold colors
   and photos with one clear, vivid subject convert best; busy foliage, fur and
   dim scenes turn to mud. Similar shades are merged, so a picture often ends up
   with fewer colors than the limit.
5. Add a row to the table above.
