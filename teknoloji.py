"""Teknoloji alt konuları. Etiket için kartta görülen başlık kanıt sayılır."""
import re

TELEFON_AD = {
    'telefon': 'Telefonlar', 'tel-iphone': 'iPhone', 'tel-samsung': 'Samsung',
    'tel-xiaomi': 'Xiaomi / Redmi / POCO', 'tel-diger': 'Diğer telefonlar',
    'tel-guncelleme': 'Güncellemeler',
}

# Telefon markası tek başına yeterli değil. Aynı markalar televizyon, saat,
# tablet, otomobil ve bilgisayar da satıyor.
IPHONE = re.compile(r'iphone|آيفون|айфон|아이폰|\bios\b', re.I)
GALAXY = re.compile(r'\b(?:galaxy|samsung)\s*(?:[safmj]\s?\d{1,3}(?:fe|s|e|u)?\b|note\s?\d|xcover|(?:z\s*)?(?:tri)?f(?:old|lip)|phones?)|\bz\s*(?:fold|flip)\s*\d', re.I)
XIAOMI = re.compile(r'\b(?:xiaomi|redmi|poco|(?-i:Mi))\s*(?:(?:note|turbo|mix(?: flip| fold)?|[akmfcx])\s*)?\d{1,2}(?!\d|\s*(?:inch|inç|["”]))|小米\d', re.I)
MODEL = re.compile(
    r'\bpixel\s*(?:\d|fold|phones?|kamera|camera|modeller)|\b(?:oneplus|oppo|realme|vivo|honor|iqoo|google pixel)\s*(?:(?:find|magic|reno|turbo|gt|ace|nord|[a-z])\s*){0,2}\d'
    r'|\b(?:motorola|moto)\s*(?:signature|edge|razr|[ge]\s*\d)|\bhuawei\s*(?:mate(?!book|pad)|pura|nova|p\d)'
    r'|\b(?:nothing|rog|cmf) phone|\b(?:nubia|redmagic|zte axon|infinix note|tecno camon|ulefone armor)\s*\d', re.I)
CIHAZ = re.compile(
    r'\b(?:smart ?phones?|phones?(?!\s+(?:call|conversation|number))|handsets?|imei|e-?sim|telefon(?!\s*(?:görüş|konuş|numara|hat|operat|dolandır|trafi|fatura))\w*)\b'
    r'|手机|手機|スマホ|スマートフォン|смартфон|هاتف|스마트폰', re.I)
AMIRAL = re.compile(r'\b(?:oneplus|oppo|honor|vivo|realme|samsung|xiaomi)\b.{0,40}\b(?:flagship|amiral gemisi)\b', re.I)
MOBIL_OS = re.compile(r'\b(?:ios|one ?ui|hyperos|miui|coloros|oxygenos|magic ?os|android\s*\d{1,2})\b', re.I)
BASKA_CIHAZ = re.compile(
    r'\b(?:watch|buds|ring|tab|pad|tablet|book|fit|band|tv|wear os|android auto|android xr|smartwatch|ipad|akıllı saat|bileklik|kulaklık|süpürge|robot|projector|router|monitör|laptop|notebook)\w*\b', re.I)
GUNCEL = re.compile(r'\b(?:güncelle\w*|güvenlik yama\w*|beta|firmware|updates?|software upgrade|security patch|ota|sürüm\w*)\b', re.I)
PERSONEL_ILANI = re.compile(r'\b(?:sözleşmeli |kadrolu )?personel\s+(?:alacak|alınıyor|alınacak|alım\w*)\b', re.I)


def telefon_etiketleri(t):
    ios = bool(IPHONE.search(t))
    galaxy = bool(GALAXY.search(t))
    xiaomi = bool(XIAOMI.search(t))
    baska = BASKA_CIHAZ.search(t)
    sistem = not baska and (MOBIL_OS.search(t) or (re.search(r'\bandroid\b', t, re.I) and GUNCEL.search(t)))
    if not (ios or galaxy or xiaomi or sistem or MODEL.search(t) or CIHAZ.search(t) or (not baska and AMIRAL.search(t))):
        return []
    etiket = ['telefon']
    if ios or re.search(r'\bapple\b', t, re.I):
        etiket.append('tel-iphone')
    if galaxy or re.search(r'\b(?:samsung(?![ ’\x27s]*(?:galaxy )?(?:watch|buds|tablet|tab|book|ring|akıllı saat))|one ?ui)\b', t, re.I):
        etiket.append('tel-samsung')
    if xiaomi or re.search(r'\b(?:xiaomi|redmi|poco|hyperos|miui)\b', t, re.I):
        etiket.append('tel-xiaomi')
    if len(etiket) == 1:
        etiket.append('tel-diger')
    if sistem or GUNCEL.search(t):
        etiket.append('tel-guncelleme')
    return etiket
