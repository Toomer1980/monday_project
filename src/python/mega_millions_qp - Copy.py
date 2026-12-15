import secrets
import sys

def is_unpopular_pattern(whites):
    # 1. Reject consecutive numbers (e.g., 12, 13)
    for i in range(len(whites) - 1):
        if whites[i + 1] - whites[i] == 1:
            return False
            
    # 2. Require at least 2 numbers above 31 (avoids birthday clustering)
    above_31 = sum(1 for n in whites if n > 31)
    if above_31 < 2:
        return False
        
    # 3. Require balanced Odd/Even split (2/3 or 3/2)
    odds = sum(1 for n in whites if n % 2 != 0)
    if odds not in (2, 3):
        return False
        
    # 4. Keep sum inside the middle statistical bell curve (130 - 220)
    if not (130 <= sum(whites) <= 220):
        return False
        
    return True

def generate_filtered_tickets(count=5):
    print(f"=== M.O.N.D.A.Y. ANTI-SPLIT QUICK-PICK ({count} PLAYS) ===")
    generated = 0
    while generated < count:
        pool = list(range(1, 71))
        whites = []
        for _ in range(5):
            pick = secrets.choice(pool)
            whites.append(pick)
            pool.remove(pick)
        whites.sort()
        
        if is_unpopular_pattern(whites):
            generated += 1
            mega_ball = secrets.randbelow(24) + 1
            formatted_whites = " - ".join(f"{n:02d}" for n in whites)
            print(f"[Play {generated:02d}] White Balls: {formatted_whites}  |  Mega Ball: {mega_ball:02d}  (Sum: {sum(whites)})")

if __name__ == "__main__":
    tickets = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    generate_filtered_tickets(tickets)