#!/usr/bin/env python3
import os
import argparse
import struct
import sys

# Ocarina of Time Unified Save Converter
# Combines functionality of GCI extraction, Checksum Fix, Name Editing, and Formats.

class OoTSaveConverter:
    @staticmethod
    def calculate_checksum(data):
        # Sum of 0x9A9 shorts (0 to 0x1351 bytes)
        if len(data) < 0x1352: return None
        checksum = 0
        for i in range(0, 0x1352, 2):
            val = struct.unpack('>H', data[i:i+2])[0]
            checksum += val
            checksum &= 0xFFFF
        return checksum

    @staticmethod
    def encode_name_ntsc(name_str):
        """Converts ASCII string to Ocarina of Time NTSC byte encoding."""
        if len(name_str) > 8: 
            print("Warning: Name truncated to 8 characters.")
            name_str = name_str[:8]
            
        encoded = bytearray()
        for char in name_str:
            val = ord(char)
            if 0x41 <= val <= 0x5A: encoded.append(val + 0x6A)   # A-Z
            elif 0x61 <= val <= 0x7A: encoded.append(val + 0x64) # a-z
            elif 0x30 <= val <= 0x39: encoded.append(val - 0x30) # 0-9
            elif char == ' ': encoded.append(0xDF)
            elif char == '.': encoded.append(0xEA)
            elif char == '-': encoded.append(0xE4)
            else: 
                print(f"Warning: Character '{char}' not supported. Using Space.")
                encoded.append(0xDF)
        
        while len(encoded) < 8: encoded.append(0xDF)
        return encoded

    @staticmethod
    def swap_16(data):
        if len(data) % 2 != 0: return data
        res = bytearray(data)
        for i in range(0, len(res), 2):
            res[i], res[i+1] = res[i+1], res[i]
        return res

    @staticmethod
    def swap_32(data):
        if len(data) % 4 != 0: data += b'\x00' * (4 - (len(data) % 4))
        res = bytearray(data)
        for i in range(0, len(res), 4):
            res[i], res[i+1], res[i+2], res[i+3] = res[i+3], res[i+2], res[i+1], res[i]
        return res

    @classmethod
    def normalize_to_be(cls, data):
        if len(data) < 4: return data
        head = data[0:4]
        if head == b'\x00\x01\x5A\x45':
            return data # Already BE
        elif head == b'\x45\x5A\x01\x00':
            return cls.swap_32(data) # LE32
        elif head == b'\x01\x00\x45\x5A':
            return cls.swap_16(data) # LE16
        return data

    @classmethod
    def extract_from_gci(cls, content):
        print("Scanning content for GCI/ZELDAZ signatures...")
        sig = b'ZELDAZ'
        offset = 0
        while True:
            offset = content.find(sig, offset)
            if offset == -1: break
            
            slot_start = offset - 0x1C
            if slot_start < 0 or slot_start + 0x1354 > len(content):
                offset += len(sig)
                continue
                
            raw_data = content[slot_start : slot_start + 0x1354]
            chk = cls.calculate_checksum(raw_data)
            try:
                stored = struct.unpack('>H', raw_data[0x1352:0x1354])[0]
            except:
                stored = -1
            
            if chk == stored:
                print(f"Found valid save data at offset 0x{slot_start:X}")
                return raw_data
                
            offset += len(sig)
        return None

    @classmethod
    def extract_save_blob(cls, input_data):
        sram_size = 0x8000
        
        # Priority 1: Large Bundle (RetroArch)
        if len(input_data) > 0x25000:
            print("Detected possible Bundle Format.")
            if len(input_data) >= 0x20800 + sram_size:
                candidate = input_data[0x20800 : 0x20800 + sram_size]
                normalized = cls.normalize_to_be(candidate)
                if normalized[0:4] == b'\x00\x01\x5A\x45':
                     print("Extracted valid SRAM from Bundle.")
                     return normalized
        
        # Priority 2: GCI Scan
        slot_data = cls.extract_from_gci(input_data)
        if slot_data:
            print("Constructing clean 32KB block from extracted save slot...")
            block = bytearray(sram_size)
            header = b'\x00\x01ZELDA'
            for i, b in enumerate(header): block[i] = b
            block[0x20 : 0x20 + len(slot_data)] = slot_data
            return block

        # Priority 3: Raw 32KB File
        if len(input_data) == sram_size:
            print("Detected Raw 32KB File.")
            return cls.normalize_to_be(input_data)
            
        print("Error: Could not automatically detect valid OoT save data.")
        return None

    @classmethod
    def create_bundle_le32(cls, save_blob_be):
        bundle_size = 296960
        sram_offset = 0x20800
        bundle = bytearray(bundle_size)
        data_le32 = cls.swap_32(save_blob_be)
        bundle[sram_offset : sram_offset + len(data_le32)] = data_le32
        return bundle

    @classmethod
    def run(cls):
        parser = argparse.ArgumentParser(description="Ocarina of Time Unified Save Converter")
        parser.add_argument("input", help="Input file path")
        parser.add_argument("output", nargs='?', help="Output filename (Optional). Auto-generated if omitted.")
        parser.add_argument("--format", "-f", choices=['mupen', 'wii', 'n64'], default='mupen',
                            help="Output format. 'mupen' (RetroArch Bundle LE32), 'wii' (Raw BE), or 'n64' (Raw BE .sav).")
        parser.add_argument("--name", help="Set Player Name (Max 8 chars). Updates checksum automatically.")
        
        args = parser.parse_args()
        
        if not os.path.exists(args.input):
            print(f"Error: File {args.input} not found.")
            sys.exit(1)
            
        out_file = args.output
        if not out_file:
            base, ext = os.path.splitext(args.input)
            if args.format == 'mupen':
                out_file = f"{base}.srm"
            elif args.format == 'n64':
                out_file = f"{base}.sav"
            else:
                out_file = "RAM_CZLE"
            print(f"No output filename provided. Using: {out_file}")
            
        print(f"Reading {args.input}...")
        with open(args.input, 'rb') as f:
            data = f.read()
            
        save_blob = cls.extract_save_blob(data)
        if not save_blob:
            print("Aborting.")
            sys.exit(1)
            
        # Apply Renaming if requested
        if args.name:
            print(f"Renaming save to '{args.name}'...")
            
            new_name_bytes = cls.encode_name_ntsc(args.name)
            save_blob[0x44 : 0x4C] = new_name_bytes
            
            # Recalculate checksum
            slot_data = save_blob[0x20 : 0x20 + 0x1352]
            new_chk = cls.calculate_checksum(slot_data)
            
            if new_chk is not None:
                struct.pack_into('>H', save_blob, 0x1372, new_chk)
                print(f"Name updated. New Checksum: 0x{new_chk:04X}")
            else:
                print("Error calculating checksum. Name update aborted.")

        print(f"Converting to format: {args.format}...")
        if args.format == 'mupen':
            final_data = cls.create_bundle_le32(save_blob)
        else:
            # Wii and N64 are both Raw Big Endian
            final_data = save_blob
            
        print(f"Writing to {out_file}...")
        with open(out_file, 'wb') as f:
            f.write(final_data)
            
        print("Success!")

if __name__ == '__main__':
    OoTSaveConverter.run()
