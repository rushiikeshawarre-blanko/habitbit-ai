import re

def normalize_food_name(name: str) -> str:
    """
    Normalize menu item names before lookup or classification.
    Strips parenthetical text, weight/volume indicators, prefixes, and suffixes.
    E.g., "Chicken Shawarma Plate" -> "Chicken Shawarma"
          "Paneer Butter Masala (Full)" -> "Paneer Butter Masala"
          "Large Coke" -> "Coca-Cola"
          "Veg Burger Meal" -> "Veg Burger"
    """
    if not name:
        return ""
    
    # 1. Trim raw string
    name_clean = name.strip()
    
    # 2. Remove text in parentheses or square brackets
    name_clean = re.sub(r'\s*[\(\[][^\]\)]*[\)\]]', '', name_clean)
    
    # 3. Remove volume / weight indicators (e.g. 500ml, 500 ml, 1ltr, 1kg, 2pcs, 2pc)
    name_clean = re.sub(r'\s*\d+\s*(ml|l|g|kg|pcs|pc|oz|ltr|ltrs|grams|pieces)\b', '', name_clean, flags=re.IGNORECASE)
    
    # 4. Remove leading/trailing dashes, slashes, or other punctuation
    name_clean = re.sub(r'^[\s\-\/\+]+|[\s\-\/\+]+$', '', name_clean)
    
    # 5. Normalize common beverage names: Coca-Cola and Diet Coca-Cola
    if re.search(r'\bdiet\s+coke\b', name_clean, re.IGNORECASE) or re.search(r'\bdiet\s+coca\s*-?\s*cola\b', name_clean, re.IGNORECASE):
        name_clean = "Diet Coca-Cola"
    elif re.search(r'\bcoke\b', name_clean, re.IGNORECASE) or re.search(r'\bcoca\s*-?\s*cola\b', name_clean, re.IGNORECASE):
        name_clean = "Coca-Cola"
    else:
        # 6. Clean common food modifiers (suffixes and prefixes)
        suffixes_to_remove = [
            r'\bmeal\b', r'\bcombo\b', r'\bplate\b', r'\bplatter\b', r'\bthali\b', 
            r'\bpack\b', r'\bbox\b', r'\bsaver\b', r'\bvalue\b', r'\bregular\b',
            r'\blarge\b', r'\bmedium\b', r'\bsmall\b', r'\bhalf\b', r'\bfull\b',
            r'\bportion\b', r'\bsingle\b', r'\bdouble\b', r'\btriple\b', r'\bmini\b',
            r'\bpiece\b', r'\bpieces\b', r'\bqty\b'
        ]
        
        prefixes_to_remove = [
            r'^\s*large\b', r'^\s*medium\b', r'^\s*small\b', r'^\s*regular\b',
            r'^\s*mini\b', r'^\s*combo\b', r'^\s*meal\b', r'^\s*super\b'
        ]
        
        # Clean suffixes repeatedly from the end
        changed = True
        while changed:
            changed = False
            for suff in suffixes_to_remove:
                pattern = suff + r'\s*$'
                new_name, count = re.subn(pattern, '', name_clean, flags=re.IGNORECASE)
                if count > 0:
                    name_clean = new_name.strip()
                    changed = True
                    
        # Clean prefixes repeatedly from the start
        changed = True
        while changed:
            changed = False
            for pre in prefixes_to_remove:
                new_name, count = re.subn(pre, '', name_clean, flags=re.IGNORECASE)
                if count > 0:
                    name_clean = new_name.strip()
                    changed = True
                    
        # Remove any lingering double spaces or punctuation
        name_clean = re.sub(r'\s+', ' ', name_clean).strip()
        name_clean = re.sub(r'^[\s\-\/\+]+|[\s\-\/\+]+$', '', name_clean).strip()
        
        # Convert to title case for canonical naming consistency
        words = name_clean.split()
        capitalized_words = []
        for w in words:
            if w.lower() in ["and", "of", "with", "or", "in", "at", "to", "for", "by"] and len(capitalized_words) > 0:
                capitalized_words.append(w.lower())
            else:
                if w.isupper() and len(w) > 1:
                    capitalized_words.append(w)
                else:
                    capitalized_words.append(w.capitalize())
        name_clean = " ".join(capitalized_words)
        
    return name_clean
