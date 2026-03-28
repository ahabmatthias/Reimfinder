"""
Reimfinder - Sucht Reime in der Datenbank
Speichere als: src/reim_suche.py
"""

import sqlite3
import sys
from phonemizer import phonemize

class ReimFinder:
    def __init__(self, db_path='../data/reime.db'):
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        
    def get_ipa_from_db(self, wort):
        """
        Sucht IPA für ein Wort in der Datenbank
        """
        cursor = self.conn.cursor()
        cursor.execute('SELECT ipa FROM woerter WHERE wort = ?', (wort,))
        result = cursor.fetchone()
        
        if result:
            return result[0]
        return None
    
    def get_ipa_espeak(self, wort):
        """
        Generiert IPA mit eSpeak (Fallback)
        """
        try:
            ipa = phonemize(
                wort,
                language='de',
                backend='espeak',
                strip=True,
                preserve_punctuation=False,
                with_stress=True
            )
            return ipa
        except Exception as e:
            print(f"eSpeak Fehler: {e}")
            return None
    
    def extrahiere_endung(self, ipa):
        """
        Extrahiert phonetische Endung
        """
        vokale = 'aeiouəɛɪɔʊyøœæɑɐɜɝɞɤɯʌ'
        
        ipa_clean = ipa.replace('ˈ', '').replace('ˌ', '').replace('ː', '')
        
        letzter_vokal_pos = -1
        for i in range(len(ipa_clean) - 1, -1, -1):
            if ipa_clean[i] in vokale:
                letzter_vokal_pos = i
                break
        
        if letzter_vokal_pos == -1:
            return ipa_clean, ipa_clean
        
        endung = ipa[letzter_vokal_pos:]
        endung_clean = ipa_clean[letzter_vokal_pos:]
        
        return endung, endung_clean
    
    def suche_reime(self, wort, nur_reine=False, max_ergebnisse=50):
        """
        Sucht Reime für ein Wort
        """
        # 1. Hole IPA für Zielwort
        ipa = self.get_ipa_from_db(wort)
        quelle = "Datenbank"
        
        if not ipa:
            print(f"'{wort}' nicht in Datenbank gefunden, nutze eSpeak...")
            ipa = self.get_ipa_espeak(wort)
            quelle = "eSpeak"
            
            if not ipa:
                print("Fehler: Konnte IPA nicht ermitteln.")
                return []
        
        # 2. Extrahiere Endung
        endung, endung_clean = self.extrahiere_endung(ipa)
        
        print(f"\n{'='*60}")
        print(f"Suche Reime für: '{wort}'")
        print(f"IPA: {ipa} (Quelle: {quelle})")
        print(f"Endung: {endung_clean}")
        print(f"{'='*60}\n")
        
        # 3. Suche in Datenbank
        cursor = self.conn.cursor()
        
        query = '''
            SELECT w.wort, w.ipa, p.endung, p.endung_clean, p.vokal_lang
            FROM woerter w
            JOIN phonem_index p ON w.id = p.wort_id
            WHERE p.endung_clean = ?
            AND w.wort != ?
            ORDER BY LENGTH(w.wort), w.wort
            LIMIT ?
        '''
        
        cursor.execute(query, (endung_clean, wort, max_ergebnisse))
        ergebnisse = cursor.fetchall()
        
        # 4. Formatiere Ergebnisse
        reime = []
        for wort_erg, ipa_erg, endung_erg, endung_clean_erg, vokal_lang in ergebnisse:
            reime.append({
                'wort': wort_erg,
                'ipa': ipa_erg,
                'endung': endung_erg,
                'vokal_lang': bool(vokal_lang)
            })
        
        return reime
    
    def zeige_reime(self, reime):
        """
        Zeigt gefundene Reime formatiert an
        """
        if not reime:
            print("Keine Reime gefunden.\n")
            return
        
        print(f"Gefundene Reime: {len(reime)}\n")
        print(f"{'Wort':<20} {'IPA':<25} {'Vokal'}")
        print("-"*60)
        
        for reim in reime:
            vokal = "lang" if reim['vokal_lang'] else "kurz"
            print(f"{reim['wort']:<20} {reim['ipa']:<25} {vokal}")
        
        print()
    
    def close(self):
        """
        Schließt Datenbankverbindung
        """
        if self.conn:
            self.conn.close()


def main():
    """
    Kommandozeilen-Interface
    """
    if len(sys.argv) < 2:
        print("Verwendung: python reim_suche.py WORT [--alle]")
        print("Beispiel: python reim_suche.py Mann")
        print("          python reim_suche.py Mann --alle  (zeigt mehr Ergebnisse)")
        sys.exit(1)
    
    wort = sys.argv[1]
    max_ergebnisse = 100 if '--alle' in sys.argv else 50
    
    finder = ReimFinder()
    reime = finder.suche_reime(wort, max_ergebnisse=max_ergebnisse)
    finder.zeige_reime(reime)
    finder.close()


if __name__ == '__main__':
    main()
