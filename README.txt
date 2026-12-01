BLACKTOP STUDIO v1.0 - NBA 2K26 (PC / Steam)
=============================================
(Português: LEIA-ME.txt)

In-game menu (F8 key) to choose, in Blacktop:
  - OUTFITS: one outfit per team (top, bottom, undershirt, backpack, accessories and
    SHOES with colorway). Changes with the game running. Classic / All-Time teams too
    (end of the list: white side and black side; per-outfit shoes don't apply to them).
  - COURT: swaps the Blacktop court (court mods go in quadras\<folder>\).
  - BALL: any of the ~420 balls in the game, or mods in bolas\<folder>\.
  - CREATE OUTFIT: build new outfits right in the menu, no file editing.
Court and ball apply from the next match, no game restart needed.
The "English / Português" button in the menu switches the language.

INSTALL
-------
1. Extract the .zip (right-click > Extract All).
2. Double-click "Instalar - Install.bat" (click "English" there to switch language) and click
   Install. Done: it installs, adds a "NBA 2K26 + Blacktop Studio" shortcut to the Desktop and
   Start menu, and shows up in Settings > Apps (to uninstall). No administrator needed.
   To update to a new version, do the same; your outfits and choices are kept.
   (You can delete the extracted folder afterwards.)
3. Set the game to WINDOWED or BORDERLESS (not exclusive fullscreen).
4. Start it with the "NBA 2K26 + Blacktop Studio" shortcut.
   The first time, a window shows the NBA 2K26 folder the mod found. If it's right, click OK;
   if not, click "Browse..." and pick the folder that has NBA2K26.exe.
   Without installing (portable): "Jogar - Play.bat" from the extracted folder also works.
5. In the Steam window pick the option WITHOUT EAC. With EAC on, the mod does nothing.
6. In game press F8. The first time wait for "Ready" (~30 s).
   Arrows move, Enter picks, Space applies, Tab switches tabs, Esc/F8 closes.
   Controller (Xbox or compatible): Menu + View together opens/closes; D-pad or stick moves,
   A picks, B goes back, X applies/saves, LB/RB switch tabs, Y switches the language.
   (The game also gets the controller presses; open the menu outside a match.)
7. Start a Blacktop match.

Optional (start with the game): Steam > NBA 2K26 > Properties > Launch options:
   "%LOCALAPPDATA%\Programs\BlacktopStudio\runtime\pythonw.exe" -I "%LOCALAPPDATA%\Programs\BlacktopStudio\steam_launch.pyw" %command%
(replace %LOCALAPPDATA% with the real path, e.g. C:\Users\<you>\AppData\Local).

FILES
-----
  trajes.json         the outfits (the Create outfit tab saves here)
  menu_config.json    which outfit each team uses
  ROUPAS_TODAS.html   searchable list of all 47k clothing items in the game
  TENIS.md            shoe list (ids) ; tenis_cores\<id>\ colorway previews
  quadras\, bolas\    put court/ball mods here (one folder per mod)
  runtime\            bundled Python 3.14 (CPython, PSF license); nothing to install
The included outfits have Portuguese names; rename them in the Create outfit tab if you like.

NOTES
-----
- The mod changes outfits and shoes in the running game's memory (no-EAC mode only), so some
  antivirus programs may flag it (false positive).
- It does not modify the game .exe. It only writes to the game's "mods" folder.
- To remove everything: Settings > Apps > Blacktop Studio > Uninstall (or the "Uninstall"
  shortcut in the Start menu). It puts the game back to original and can keep your outfits.
- Use at your own risk. Do not use online.

## License / Licença

Copyright (C) 2026 namedkevin777

Licensed under the GNU General Public License v3.0 (see `LICENSE`). The license covers the code in this repository only and grants no rights to NBA 2K26 or any 2K / NBA content, names or trademarks. NBA 2K26 is a trademark of Take-Two Interactive / 2K. Fan-made, non-commercial.
