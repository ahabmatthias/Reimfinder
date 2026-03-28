"""
Lädt ipa-dict Daten und baut SQLite-Datenbank auf
Speichere als: src/build_database.py
"""

import sqlite3
import requests
import re
import os

class DatabaseBuilder:
    def __init__(self, db_path='../data/reime.db'):
        self.db_path = db_path
        self.conn = None
        
    def download_ipa_dict(self, output_path='../data/de.txt'):
        """
        Prüft ob ipa-dict Datei existiert, lädt sie nur bei Bedarf herunter
        """
        # Prüfe, ob Datei schon existiert
        if os.path.exists(output_path):
            print(f"✓ Datei gefunden: {output_path}")
            return output_path
        
        # Nur wenn Datei nicht existiert
        url = 'https://raw.githubusercontent.com/open-dict-data/ipa-dict/master/data/de.txt'
        print(f"Datei nicht gefunden, lade herunter von {url}...")
        
        # Erstelle Ordner falls nicht vorhanden
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        response = requests.get(url)
        response.raise_for_status()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(response.text)
        
        print(f"✓ Download abgeschlossen: {output_path}")
        return output_path
    
    def create_tables(self):
        """
        Erstellt Datenbank-Tabellen
        """
        self.conn = sqlite3.connect(self.db_path)
        cursor = self.conn.cursor()
        
        # Lösche alte Tabellen falls vorhanden
        cursor.execute('DROP TABLE IF EXISTS phonem_index')
        cursor.execute('DROP TABLE IF EXISTS woerter')
        
        # Haupttabelle: Wörter mit IPA
        cursor.execute('''
            CREATE TABLE woerter (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                wort TEXT NOT NULL UNIQUE,
                ipa TEXT NOT NULL,
                quelle TEXT DEFAULT 'ipa-dict'
            )
        ''')
        
        # Index-Tabelle für schnelle Reimsuche
        cursor.execute('''
            CREATE TABLE phonem_index (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                wort_id INTEGER,
                endung TEXT NOT NULL,
                endung_clean TEXT NOT NULL,
                vokal_lang BOOLEAN,
                laenge INTEGER,
                FOREIGN KEY (wort_id) REFERENCES woerter(id)
            )
        ''')
        
        # Indizes für schnelle Suche
        cursor.execute('CREATE INDEX idx_wort ON woerter(wort)')
        cursor.execute('CREATE INDEX idx_endung ON phonem_index(endung_clean)')
        
        self.conn.commit()
        print("Tabellen erstellt.")
    
    def parse_ipa_line(self, line):
        """
        Parst eine Zeile aus ipa-dict
        Format: wort /ipa/
        oder: wort /ipa1/, /ipa2/
        """
        line = line.strip()
        if not line or line.startswith('#'):
            return None
        
        # Teile bei erstem Leerzeichen
        parts = line.split(None, 1)
        if len(parts) != 2:
            return None
        
        wort = parts[0]
        ipa_part = parts[1]
        
        # Nimm nur erste IPA-Variante (falls mehrere)
        ipa_match = re.search(r'/([^/]+)/', ipa_part)
        if not ipa_match:
            return None
        
        ipa = ipa_match.group(1)
        
        return wort, ipa
    
    def extrahiere_endung(self, ipa):
        """
        Extrahiert phonetische Endung ab letztem Vokal
        """
        # IPA-Vokale (häufigste in Deutsch)
        vokale = 'aeiouəɛɪɔʊyøœæɑɐɜɝɞɤɯʌ'
        
        # Betonungszeichen entfernen für cleane Version
        ipa_clean = ipa.replace('ˈ', '').replace('ˌ', '').replace('ː', '')
        
        # Finde letzten Vokal
        letzter_vokal_pos = -1
        for i in range(len(ipa_clean) - 1, -1, -1):
            if ipa_clean[i] in vokale:
                letzter_vokal_pos = i
                break
        
        if letzter_vokal_pos == -1:
            return ipa_clean, ipa_clean, False
        
        # Endung ab letztem Vokal
        endung = ipa[letzter_vokal_pos:]
        endung_clean = ipa_clean[letzter_vokal_pos:]
        
        # Prüfe auf Längungszeichen (ː)
        vokal_lang = 'ː' in endung
        
        return endung, endung_clean, vokal_lang
    
    def import_ipa_dict(self, file_path='../data/de.txt'):
        """
        Importiert ipa-dict in Datenbank
        """
        print(f"Importiere Daten aus {file_path}...")
        
        cursor = self.conn.cursor()
        
        imported = 0
        errors = 0
        
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                result = self.parse_ipa_line(line)
                
                if not result:
                    continue
                
                wort, ipa = result
                
                try:
                    # Füge Wort hinzu
                    cursor.execute(
                        'INSERT INTO woerter (wort, ipa) VALUES (?, ?)',
                        (wort, ipa)
                    )
                    wort_id = cursor.lastrowid
                    
                    # Berechne Endung
                    endung, endung_clean, vokal_lang = self.extrahiere_endung(ipa)
                    
                    # Füge Phonem-Index hinzu
                    cursor.execute('''
                        INSERT INTO phonem_index 
                        (wort_id, endung, endung_clean, vokal_lang, laenge) 
                        VALUES (?, ?, ?, ?, ?)
                    ''', (wort_id, endung, endung_clean, vokal_lang, len(ipa)))
                    
                    imported += 1
                    
                    if imported % 1000 == 0:
                        print(f"  {imported} Wörter importiert...")
                        self.conn.commit()
                
                except sqlite3.IntegrityError:
                    # Duplikat - überspringen
                    errors += 1
                except Exception as e:
                    print(f"Fehler in Zeile {line_num}: {e}")
                    errors += 1
        
        self.conn.commit()
        print(f"\nImport abgeschlossen:")
        print(f"  ✓ {imported} Wörter importiert")
        print(f"  ✗ {errors} Fehler/Duplikate übersprungen")
    
    def show_stats(self):
        """
        Zeigt Statistiken zur Datenbank
        """
        cursor = self.conn.cursor()
        
        # Anzahl Wörter
        cursor.execute('SELECT COUNT(*) FROM woerter')
        total = cursor.fetchone()[0]
        
        # Anzahl lange vs. kurze Vokale
        cursor.execute('SELECT COUNT(*) FROM phonem_index WHERE vokal_lang = 1')
        lange_vokale = cursor.fetchone()[0]
        
        # Beispielwörter
        cursor.execute('''
            SELECT w.wort, w.ipa, p.endung_clean, p.vokal_lang
            FROM woerter w
            JOIN phonem_index p ON w.id = p.wort_id
            LIMIT 10
        ''')
        beispiele = cursor.fetchall()
        
        print("\n" + "="*60)
        print("DATENBANK-STATISTIK")
        print("="*60)
        print(f"Gesamt Wörter:        {total:,}")
        print(f"Lange Vokale:         {lange_vokale:,}")
        print(f"Kurze Vokale:         {total - lange_vokale:,}")
        print("\nBeispielwörter:")
        print("-"*60)
        print(f"{'Wort':<15} {'IPA':<20} {'Endung':<10} {'Lang?'}")
        print("-"*60)
        for wort, ipa, endung, lang in beispiele:
            print(f"{wort:<15} {ipa:<20} {endung:<10} {'Ja' if lang else 'Nein'}")
        print("="*60)
    
    def close(self):
        """
        Schließt Datenbankverbindung
        """
        if self.conn:
            self.conn.close()


def main():
    """
    Hauptfunktion - baut Datenbank auf
    """
    print("="*60)
    print("REIMFINDER - DATENBANK BUILDER")
    print("="*60)
    print()
    
    builder = DatabaseBuilder()
    
    # 1. Download ipa-dict
    ipa_file = builder.download_ipa_dict()
    print()
    
    # 2. Erstelle Datenbank
    builder.create_tables()
    print()
    
    # 3. Importiere Daten
    builder.import_ipa_dict(ipa_file)
    print()
    
    # 4. Zeige Statistiken
    builder.show_stats()
    
    # 5. Schließe Verbindung
    builder.close()
    
    print("\n✓ Datenbank erfolgreich erstellt: data/reime.db")
    print("Du kannst jetzt mit dem Reimfinder arbeiten!")


if __name__ == '__main__':
    main()
