# Ocarina of Time Save Converter Tools

This tool allows you to extract, convert, and edit save files for **The Legend of Zelda: Ocarina of Time** (N64).

**Source Compatibility**: 
It is specifically designed for and tested with **The Legend of Zelda: Ocarina of Time Master Quest** (GameCube). This version works by running an official N64 emulator on the GameCube, meaning the `.gci` save file contains an embedded N64 SRAM dump that this tool extracts.

## Tools Included

### `oot_save_converter.py`
The all-in-one utility for converting and editing save files.
- **Input**: GameCube `.gci` files (Master Quest), RetroArch `.srm` bundles, or raw `.bin/.sav` saves.
- **Output**: 
  - **RetroArch (`.srm`)**: 296KB Bundle format (Little Endian).
  - **Wii Virtual Console (`RAM_CZLE`)**: 32KB Raw format (Big Endian).
  - **N64 Flashcart (`.sav`)**: 32KB Raw format (Big Endian) for SummerCart64 / EverDrive.
- **Features**:
  - **Renaming**: Safely rename Slot 1 (Link, Zelda, etc.) with automatic checksum recalculation.

---

## Usage

### 1. Converting Saves

**Extract from GCI to RetroArch (Mupen64Plus)**
```bash
python3 oot_save_converter.py 01-D43E-ZELDA.gci
```
*Output: `01-D43E-ZELDA.srm` (Place this in your RetroArch saves folder).*

**Extract from GCI to N64 (SummerCart64)**
```bash
python3 oot_save_converter.py 01-D43E-ZELDA.gci --format n64
```
*Output: `01-D43E-ZELDA.sav` (Copy to your SD card).*

### 2. Converting and Renaming in One Step

You can convert the format AND rename the save slot at the same time.

**Convert GCI to N64 and Rename to "Link"**
```bash
python3 oot_save_converter.py 01-D43E-ZELDA.gci --format n64 --name Link
```
*Output: `01-D43E-ZELDA.sav` with Slot 1 name set to "Link".*

### 3. Renaming Existing Saves

You can also use the tool just to rename an existing save file. Just specify the input file and the same format as output.

**Rename a SummerCart64 Save**
```bash
python3 oot_save_converter.py "Legend of Zelda.sav" --format n64 --name Link
```
*Updates the save file with the new name.*

**Rename a RetroArch Save**
```bash
python3 oot_save_converter.py "Legend of Zelda.srm" --format mupen --name Link
```
*Updates the bundle file with the new name.*
