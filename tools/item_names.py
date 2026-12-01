"""Nomes legíveis para as peças do jogo: 'tshirt_ss_solid_wht' -> 'Camiseta Branca Lisa Manga Curta'
(pt) / 'Solid White Short-Sleeve T-Shirt' (en). Regras simples: tipo de peça + marca + time + cores
+ detalhes; o que não é conhecido e não é "código interno" entra no fim com a primeira letra maiúscula.
pretty(nome, 'pt'|'en'); search_text(nome) = texto para a busca (código + pt + en, sem acentos)."""
import functools, re, unicodedata

# ---------- tipo de peça: token -> (pt, gênero, en); gênero m/f/mp/fp (p = plural)
NOUN = {
    'tshirt': ('Camiseta', 'f', 'T-Shirt'), 'hoodie': ('Moletom com Capuz', 'm', 'Hoodie'),
    'jersey': ('Camisa', 'f', 'Jersey'), 'jacket': ('Jaqueta', 'f', 'Jacket'),
    'sweatshirt': ('Moletom', 'm', 'Sweatshirt'), 'compressionshirt': ('Camisa de Compressão', 'f', 'Compression Shirt'),
    'compressionpants': ('Calça de Compressão', 'f', 'Compression Pants'),
    'bdshirt': ('Camisa Social', 'f', 'Button-Down Shirt'), 'tanktop': ('Regata', 'f', 'Tank Top'),
    'polo': ('Camisa Polo', 'f', 'Polo'), 'shirt': ('Camisa', 'f', 'Shirt'),
    'flannel': ('Camisa de Flanela', 'f', 'Flannel'), 'blazer': ('Blazer', 'm', 'Blazer'),
    'cardigan': ('Cardigã', 'm', 'Cardigan'), 'sweater': ('Suéter', 'm', 'Sweater'),
    'uglysweater': ('Suéter de Natal', 'm', 'Ugly Sweater'), 'vest': ('Colete', 'm', 'Vest'),
    'croptop': ('Cropped', 'm', 'Crop Top'), 'warmup': ('Agasalho', 'm', 'Warm-Up'),
    'track': ('Agasalho', 'm', 'Track'), 'robe': ('Roupão', 'm', 'Robe'), 'onesie': ('Macacão', 'm', 'Onesie'),
    'bodysuit': ('Macacão', 'm', 'Bodysuit'), 'racesuit': ('Macacão de Corrida', 'm', 'Race Suit'),
    'armor': ('Armadura', 'f', 'Armor'), 'cyborg': ('Ciborgue', 'm', 'Cyborg'),
    'martialarts': ('Kimono', 'm', 'Martial Arts Gi'), 'referee': ('Uniforme de Juiz', 'm', 'Referee Shirt'),
    'shorts': ('Bermuda', 'f', 'Shorts'), 'short': ('Bermuda', 'f', 'Shorts'),
    'jogger': ('Calça Jogger', 'f', 'Joggers'), 'jeans': ('Calça Jeans', 'f', 'Jeans'),
    'sweats': ('Calça de Moletom', 'f', 'Sweatpants'), 'cargo': ('Calça Cargo', 'f', 'Cargo Pants'),
    'overall': ('Jardineira', 'f', 'Overalls'), 'boxerbrief': ('Cueca Boxer', 'f', 'Boxer Briefs'),
    'pants': ('Calça', 'f', 'Pants'), 'backpack': ('Mochila', 'f', 'Backpack'), 'bag': ('Bolsa', 'f', 'Bag'),
    'hat': ('Chapéu', 'm', 'Hat'), 'beanie': ('Gorro', 'm', 'Beanie'), 'bucket': ('Chapéu Bucket', 'm', 'Bucket Hat'),
    'visor': ('Viseira', 'f', 'Visor'), 'durag': ('Durag', 'f', 'Durag'), 'headband': ('Faixa de Cabeça', 'f', 'Headband'),
    'bonnet': ('Touca', 'f', 'Bonnet'), 'helmet': ('Capacete', 'm', 'Helmet'), 'ring': ('Anel', 'm', 'Ring'),
    'necklace': ('Colar', 'm', 'Necklace'), 'chain': ('Corrente', 'f', 'Chain'), 'watch': ('Relógio', 'm', 'Watch'),
    'bracelet': ('Pulseira', 'f', 'Bracelet'), 'bangle': ('Bracelete', 'm', 'Bangle'),
    'wristband': ('Munhequeira', 'f', 'Wristband'), 'sunglasses': ('Óculos de Sol', 'mp', 'Sunglasses'),
    'glasses': ('Óculos', 'mp', 'Glasses'), 'goggles': ('Óculos de Proteção', 'mp', 'Goggles'),
    'glove': ('Luva', 'f', 'Glove'), 'gloves': ('Luvas', 'fp', 'Gloves'), 'mask': ('Máscara', 'f', 'Mask'),
    'facemask': ('Máscara Facial', 'f', 'Face Mask'), 'piercing': ('Piercing', 'm', 'Piercing'),
    'earring': ('Brinco', 'm', 'Earring'), 'belt': ('Cinto', 'm', 'Belt'), 'tie': ('Gravata', 'f', 'Tie'),
    'bowtie': ('Gravata Borboleta', 'f', 'Bow Tie'), 'scarf': ('Cachecol', 'm', 'Scarf'),
    'towel': ('Toalha', 'f', 'Towel'), 'beachtowel': ('Toalha de Praia', 'f', 'Beach Towel'),
    'headphone': ('Fone de Ouvido', 'm', 'Headphones'), 'headphones': ('Fone de Ouvido', 'm', 'Headphones'),
    'shoes': ('Tênis', 'mp', 'Shoes'), 'sneaker': ('Tênis', 'mp', 'Sneakers'), 'cape': ('Capa', 'f', 'Cape'),
    'sock': ('Meia', 'f', 'Sock'), 'socks': ('Meias', 'fp', 'Socks'), 'armsleeve': ('Manguito', 'm', 'Arm Sleeve'),
    'legsleeve': ('Perneira', 'f', 'Leg Sleeve'), 'kneesleeve': ('Joelheira', 'f', 'Knee Sleeve'),
    'calfsleeve': ('Panturrilheira', 'f', 'Calf Sleeve'), 'elbowband': ('Cotoveleira', 'f', 'Elbow Band'),
    'elbowsleeve': ('Cotoveleira', 'f', 'Elbow Sleeve'), 'elbowpad': ('Cotoveleira Acolchoada', 'f', 'Elbow Pad'),
    'kneepad': ('Joelheira Acolchoada', 'f', 'Knee Pad'), 'kneebrace': ('Joelheira Ortopédica', 'f', 'Knee Brace'),
    'fingertape': ('Esparadrapo no Dedo', 'm', 'Finger Tape'), 'handtape': ('Esparadrapo na Mão', 'm', 'Hand Tape'),
    'wristtape': ('Esparadrapo no Pulso', 'm', 'Wrist Tape'), 'ankletape': ('Esparadrapo no Tornozelo', 'm', 'Ankle Tape'),
    'foamfinger': ('Mão de Espuma', 'f', 'Foam Finger'), 'nailpolish': ('Esmalte', 'm', 'Nail Polish'),
    'lanyard': ('Cordão', 'm', 'Lanyard'), 'whistle': ('Apito', 'm', 'Whistle'), 'cup': ('Copo', 'm', 'Cup'),
    'cellphone': ('Celular', 'm', 'Phone'), 'chicken': ('Fantasia de Galinha', 'f', 'Chicken Costume'),
    'floaties': ('Boias de Braço', 'fp', 'Floaties'), 'innertube': ('Boia', 'f', 'Inner Tube'),
    'slides': ('Chinelo', 'm', 'Slides'), 'clog': ('Tamanco', 'm', 'Clogs'), 'costume': ('Fantasia', 'f', 'Costume'),
    'moto': ('Capacete de Moto', 'm', 'Moto Helmet'), 'medallion': ('Medalhão', 'm', 'Medallion'),
    'bambam': ('Fantasia Bam Bam', 'f', 'Bam Bam Costume'),
}
# dois tokens seguidos que viram outra peça
PAIR = {
    ('basketball', 'jersey'): ('Regata de Basquete', 'f', 'Basketball Jersey'),
    ('basketball', 'shorts'): ('Bermuda de Basquete', 'f', 'Basketball Shorts'),
    ('baseball', 'jersey'): ('Camisa de Beisebol', 'f', 'Baseball Jersey'),
    ('hockey', 'jersey'): ('Camisa de Hóquei', 'f', 'Hockey Jersey'),
    ('football', 'jersey'): ('Camisa de Futebol Americano', 'f', 'Football Jersey'),
    ('soccer', 'jersey'): ('Camisa de Futebol', 'f', 'Soccer Jersey'),
    ('rugby', 'shirt'): ('Camisa de Rúgbi', 'f', 'Rugby Shirt'),
    ('hat', 'baseball'): ('Boné', 'm', 'Cap'), ('hat', 'beanie'): ('Gorro', 'm', 'Beanie'),
    ('hat', 'bucket'): ('Chapéu Bucket', 'm', 'Bucket Hat'), ('hat', 'visor'): ('Viseira', 'f', 'Visor'),
    ('hat', 'cowboy'): ('Chapéu de Cowboy', 'm', 'Cowboy Hat'), ('hat', 'durag'): ('Durag', 'f', 'Durag'),
    ('hat', 'ski'): ('Gorro de Esqui', 'm', 'Ski Hat'), ('hat', 'boat'): ('Chapéu de Marinheiro', 'm', 'Boater Hat'),
    ('track', 'jacket'): ('Jaqueta de Agasalho', 'f', 'Track Jacket'),
    ('track', 'pants'): ('Calça de Agasalho', 'f', 'Track Pants'),
    ('warmup', 'jacket'): ('Jaqueta de Aquecimento', 'f', 'Warm-Up Jacket'),
    ('warmup', 'pants'): ('Calça de Aquecimento', 'f', 'Warm-Up Pants'),
    ('warmup', 'shirt'): ('Camisa de Aquecimento', 'f', 'Warm-Up Shirt'),
    ('business', 'pants'): ('Calça Social', 'f', 'Dress Pants'),
    ('business', 'shorts'): ('Bermuda Social', 'f', 'Dress Shorts'),
    ('swim', 'trunks'): ('Sunga', 'f', 'Swim Trunks'), ('swim', 'shorts'): ('Bermuda de Praia', 'f', 'Swim Shorts'),
}
BUSINESS = ('Calça Social', 'f', 'Dress Pants')

# ---------- cores: token -> (pt m, pt f, en)
COLOR = {
    'blk': ('Preto', 'Preta', 'Black'), 'wht': ('Branco', 'Branca', 'White'), 'blu': ('Azul', 'Azul', 'Blue'),
    'red': ('Vermelho', 'Vermelha', 'Red'), 'grn': ('Verde', 'Verde', 'Green'), 'gry': ('Cinza', 'Cinza', 'Gray'),
    'pur': ('Roxo', 'Roxa', 'Purple'), 'org': ('Laranja', 'Laranja', 'Orange'), 'yel': ('Amarelo', 'Amarela', 'Yellow'),
    'pnk': ('Rosa', 'Rosa', 'Pink'), 'brn': ('Marrom', 'Marrom', 'Brown'), 'tan': ('Bege', 'Bege', 'Tan'),
    'bge': ('Bege', 'Bege', 'Beige'), 'gld': ('Dourado', 'Dourada', 'Gold'), 'slv': ('Prateado', 'Prateada', 'Silver'),
    'nvy': ('Azul-Marinho', 'Azul-Marinho', 'Navy'), 'teal': ('Azul-Petróleo', 'Azul-Petróleo', 'Teal'),
    'trq': ('Turquesa', 'Turquesa', 'Turquoise'), 'crm': ('Creme', 'Creme', 'Cream'), 'khk': ('Cáqui', 'Cáqui', 'Khaki'),
    'mrn': ('Bordô', 'Bordô', 'Maroon'), 'olv': ('Verde-Oliva', 'Verde-Oliva', 'Olive'),
    'rsegld': ('Ouro Rosé', 'Ouro Rosé', 'Rose Gold'), 'iri': ('Furta-Cor', 'Furta-Cor', 'Iridescent'),
    'multi': ('Colorido', 'Colorida', 'Multicolor'), 'neon': ('Neon', 'Neon', 'Neon'),
}
for _w, _k in (('black', 'blk'), ('white', 'wht'), ('blue', 'blu'), ('green', 'grn'), ('gold', 'gld'),
               ('silver', 'slv'), ('navy', 'nvy'), ('gray', 'gry'), ('grey', 'gry'), ('pink', 'pnk'),
               ('purple', 'pur'), ('orange', 'org'), ('yellow', 'yel'), ('brown', 'brn')):
    COLOR[_w] = COLOR[_k]
SHADE = {'dk': ('Escuro', 'Dark'), 'lt': ('Claro', 'Light'), 'hot': ('Choque', 'Hot'), 'ros': ('Rosé', 'Rose'),
         'nvy': ('Marinho', 'Navy')}

# ---------- detalhes: token -> (pt m, pt f, en); pt invariável quando m == f
MOD = {
    'solid': ('Liso', 'Lisa', 'Solid'), 'ss': ('Manga Curta', 'Manga Curta', 'Short-Sleeve'),
    'ls': ('Manga Longa', 'Manga Longa', 'Long-Sleeve'), 'sleeveless': ('sem Manga', 'sem Manga', 'Sleeveless'),
    'oversize': ('Oversized', 'Oversized', 'Oversized'), 'retro': ('Retrô', 'Retrô', 'Retro'),
    'camo': ('Camuflado', 'Camuflada', 'Camo'), 'camodigi': ('Camuflado Digital', 'Camuflada Digital', 'Digital Camo'),
    'vintage': ('Vintage', 'Vintage', 'Vintage'), 'striped': ('Listrado', 'Listrada', 'Striped'),
    'stripes': ('Listrado', 'Listrada', 'Striped'), 'stripe': ('com Faixa', 'com Faixa', 'Stripe'),
    'sidestripe': ('com Faixa Lateral', 'com Faixa Lateral', 'Side-Stripe'),
    'pinstripe': ('Risca de Giz', 'Risca de Giz', 'Pinstripe'), 'plaid': ('Xadrez', 'Xadrez', 'Plaid'),
    'checker': ('Quadriculado', 'Quadriculada', 'Checkered'), 'floral': ('Floral', 'Floral', 'Floral'),
    'tiedye': ('Tie-Dye', 'Tie-Dye', 'Tie-Dye'), 'denim': ('Jeans', 'Jeans', 'Denim'),
    'denimsolid': ('Jeans', 'Jeans', 'Denim'), 'leather': ('de Couro', 'de Couro', 'Leather'),
    'quilted': ('Acolchoado', 'Acolchoada', 'Quilted'), 'varsity': ('College', 'College', 'Varsity'),
    'hawaiian': ('Havaiano', 'Havaiana', 'Hawaiian'), 'zipcls': ('Fechado', 'Fechada', 'Zipped'),
    'zipopn': ('Aberto', 'Aberta', 'Open'), 'quarterzip': ('Meio-Zíper', 'Meio-Zíper', 'Quarter-Zip'),
    'pullover': ('Fechado', 'Fechada', 'Pullover'), 'washed': ('Desbotado', 'Desbotada', 'Washed'),
    'worn': ('Gasto', 'Gasta', 'Worn'), 'crop': ('Cropped', 'Cropped', 'Cropped'),
    'animal': ('Animal Print', 'Animal Print', 'Animal Print'), 'leopard': ('Oncinha', 'Oncinha', 'Leopard'),
    'zebra': ('Zebrado', 'Zebrada', 'Zebra'), 'tiger': ('Tigrado', 'Tigrada', 'Tiger'),
    'marble': ('Marmorizado', 'Marmorizada', 'Marble'), 'galaxy': ('Galáxia', 'Galáxia', 'Galaxy'),
    'flame': ('com Chamas', 'com Chamas', 'Flame'), 'lightning': ('com Raios', 'com Raios', 'Lightning'),
    'paisley': ('Paisley', 'Paisley', 'Paisley'), 'gradient': ('Degradê', 'Degradê', 'Gradient'),
    'fade': ('Degradê', 'Degradê', 'Fade'), 'splatter': ('Respingado', 'Respingada', 'Splatter'),
    'speckle': ('Salpicado', 'Salpicada', 'Speckled'), 'dots': ('de Bolinhas', 'de Bolinhas', 'Polka-Dot'),
    'geometric': ('Geométrico', 'Geométrica', 'Geometric'), 'abstract': ('Abstrato', 'Abstrata', 'Abstract'),
    'metal': ('Metálico', 'Metálica', 'Metal'), 'emissive': ('Brilhante', 'Brilhante', 'Glowing'),
    'pastel': ('Pastel', 'Pastel', 'Pastel'), 'heather': ('Mescla', 'Mescla', 'Heather'),
    'tall': ('Comprido', 'Comprida', 'Tall'), 'long': ('Comprido', 'Comprida', 'Long'),
    'slouch': ('Largo', 'Larga', 'Slouch'), 'flat': ('Aba Reta', 'Aba Reta', 'Flat-Brim'),
    'curve': ('Aba Curva', 'Aba Curva', 'Curved-Brim'), 'fit': ('Ajustado', 'Ajustada', 'Fitted'),
    'untucked': ('por Fora', 'por Fora', 'Untucked'), 'tuck': ('por Dentro', 'por Dentro', 'Tucked'),
    'rolled': ('Dobrado', 'Dobrada', 'Rolled'), 'scrunch': ('Franzido', 'Franzida', 'Scrunched'),
    'twotone': ('Bicolor', 'Bicolor', 'Two-Tone'), 'logo': ('com Logo', 'com Logo', 'Logo'),
    'bigface': ('Logo Grande', 'Logo Grande', 'Big Logo'), 'wordmark': ('com Nome', 'com Nome', 'Wordmark'),
    'script': ('com Nome', 'com Nome', 'Script'), 'teamlogo': ('com Logo do Time', 'com Logo do Time', 'Team Logo'),
    'teamcolor': ('Cor do Time', 'Cor do Time', 'Team Color'), 'swoosh': ('com Swoosh', 'com Swoosh', 'Swoosh'),
    'jumpman': ('Jumpman', 'Jumpman', 'Jumpman'), 'crew': ('Gola Careca', 'Gola Careca', 'Crew-Neck'),
    'cutout': ('Vazado', 'Vazada', 'Cutout'), 'military': ('Militar', 'Militar', 'Military'),
    'woodland': ('Camuflado', 'Camuflada', 'Woodland Camo'), 'digi': ('Digital', 'Digital', 'Digital'),
    'stars': ('de Estrelas', 'de Estrelas', 'Stars'), 'hearts': ('de Corações', 'de Corações', 'Hearts'),
    'skull': ('de Caveira', 'de Caveira', 'Skull'), 'flag': ('de Bandeira', 'de Bandeira', 'Flag'),
    'diamond': ('de Diamante', 'de Diamante', 'Diamond'), 'butterfly': ('de Borboleta', 'de Borboleta', 'Butterfly'),
    'dragon': ('de Dragão', 'de Dragão', 'Dragon'), 'crown': ('de Coroa', 'de Coroa', 'Crown'),
    'grid': ('Quadriculado', 'Quadriculada', 'Grid'), 'triangle': ('de Triângulos', 'de Triângulos', 'Triangle'),
    'holiday': ('Natalino', 'Natalina', 'Holiday'), 'xmas': ('de Natal', 'de Natal', 'Christmas'),
    'santa': ('de Papai Noel', 'de Papai Noel', 'Santa'), 'hallow': ('de Halloween', 'de Halloween', 'Halloween'),
    'valentine': ('de Namorados', 'de Namorados', "Valentine's"), 'stpatricks': ('de St. Patrick', 'de St. Patrick', "St. Patrick's"),
    'newyear': ('de Ano Novo', 'de Ano Novo', "New Year's"), 'cny': ('de Ano Novo Chinês', 'de Ano Novo Chinês', 'Lunar New Year'),
    'allstar': ('All-Star', 'All-Star', 'All-Star'), 'championship': ('do Título', 'do Título', 'Championship'),
    'champions': ('de Campeão', 'de Campeão', 'Champions'), 'playoffs': ('dos Playoffs', 'dos Playoffs', 'Playoffs'),
    'city': ('City Edition', 'City Edition', 'City Edition'), 'statement': ('Statement', 'Statement', 'Statement'),
    'association': ('Association', 'Association', 'Association'), 'icon': ('Icon', 'Icon', 'Icon'),
    'home': ('de Casa', 'de Casa', 'Home'), 'away': ('de Visitante', 'de Visitante', 'Away'),
    'alt': ('Alternativo', 'Alternativa', 'Alternate'), 'practice': ('de Treino', 'de Treino', 'Practice'),
    'pregame': ('de Pré-Jogo', 'de Pré-Jogo', 'Pregame'), 'snapback': ('Snapback', 'Snapback', 'Snapback'),
    'vneck': ('Gola V', 'Gola V', 'V-Neck'), 'mesh': ('de Tela', 'de Tela', 'Mesh'),
    'satin': ('de Cetim', 'de Cetim', 'Satin'), 'fleece': ('de Fleece', 'de Fleece', 'Fleece'),
    'knit': ('de Tricô', 'de Tricô', 'Knit'), 'puffer': ('Puffer', 'Puffer', 'Puffer'),
    'cuban': ('Cubana', 'Cubana', 'Cuban'), 'rope': ('Corda', 'Corda', 'Rope'),
    'tennis': ('Tennis', 'Tennis', 'Tennis'), 'left': ('Esquerdo', 'Esquerda', 'Left'),
    'right': ('Direito', 'Direita', 'Right'), 'half': ('Meio', 'Meia', 'Half'),
    'compression': ('de Compressão', 'de Compressão', 'Compression'), 'muscle': ('Musculoso', 'Musculosa', 'Muscle'),
}

BRAND = {
    'nike': 'Nike', 'jordan': 'Jordan', 'adidas': 'adidas', 'puma': 'Puma', 'mitchellandness': 'Mitchell & Ness',
    'newera': 'New Era', '47brand': "'47", 'newbalance': 'New Balance', 'converse': 'Converse',
    'palmangels': 'Palm Angels', 'truereligion': 'True Religion', 'denimtears': 'Denim Tears', 'sp5der': 'Sp5der',
    'fogessentials': 'Fear of God Essentials', 'culturekings': 'Culture Kings', 'malbon': 'Malbon',
    'wildcollective': 'Wild Collective', 'antisocialclub': 'Anti Social Social Club', 'trapstar': 'Trapstar',
    'kidsofimmigrants': 'Kids of Immigrants', 'hellstar': 'Hellstar', 'braindead': 'Brain Dead', 'kidsuper': 'KidSuper',
    'billionaireboysclub': 'Billionaire Boys Club', 'ovo': 'OVO', 'playasociety': 'Playa Society',
    'washeddads': 'Washed Dads', 'couldabeenrecords': 'Coulda Been Records', 'counterpoint': 'Counterpoint',
    'homage': 'Homage', 'slam': 'SLAM', 'wilson': 'Wilson', 'statefarm': 'State Farm', 'tissot': 'Tissot',
    'crocs': 'Crocs', 'paperplanes': 'Paper Planes', 'islide': 'ISlide', 'saintmorta': 'Saint Morta',
    'lafrance': 'LaFrance', 'lostshdws': 'Lost Shdws', 'dietstartsmonday': 'Diet Starts Monday',
    'kevin': None, 'rivington': 'Rivington', 'hiddenny': 'Hidden NY', 'loiter': 'Loiter', 'clout': 'Clout',
    'therec': 'The Rec', 'spalding': 'Spalding', 'champion': 'Champion', 'reebok': 'Reebok',
    'underarmour': 'Under Armour', 'anta': 'Anta', 'lining': 'Li-Ning', 'beats': 'Beats', 'gatorade': 'Gatorade',
}
TEAM = {
    'atl': 'Hawks', 'bos': 'Celtics', 'bkn': 'Nets', 'cha': 'Hornets', 'chi': 'Bulls', 'cle': 'Cavaliers',
    'dal': 'Mavericks', 'den': 'Nuggets', 'det': 'Pistons', 'gsw': 'Warriors', 'hou': 'Rockets', 'ind': 'Pacers',
    'lac': 'Clippers', 'lal': 'Lakers', 'mem': 'Grizzlies', 'mia': 'Heat', 'mil': 'Bucks', 'min': 'Timberwolves',
    'nop': 'Pelicans', 'nyk': 'Knicks', 'okc': 'Thunder', 'orl': 'Magic', 'phi': '76ers', 'phx': 'Suns',
    'pho': 'Suns', 'por': 'Trail Blazers', 'sac': 'Kings', 'sas': 'Spurs', 'tor': 'Raptors', 'uta': 'Jazz',
    'was': 'Wizards',
}
# códigos internos do jogo que não dizem nada para quem escolhe a roupa
NOISE = set('''acc classic team core back u v full up current crowd areacode prostandard myplayer secondary
primary citypop 2kwnba eleague3v3 2kevents fisll parkafterdark historic ani opn cls ptc player01 player02 player03
player04 pad ball eleague gleague 2kleague round21 gameday 2kmycareer 2kchampionship 2kday playername teams
outsourced 2ktv 2ksayings first second third fourth fifth hmdd animated logostacked eventday mtc twokgeneric con
storeoutfits index wntd tsc tsc2 tpc tpc2 esport cleanup ringceremony layuplacer partiallogo provinggrounds proam
2kcrew 2kstorymode 2kmygm 2kgraphic hwc nochain snap basketball baseball hockey football soccer swim
2kcollege nba wnba college myteam sp o est gs ny la jr generic default base var opt new old item tex'''.split())
DECADE = re.compile(r'^(19|20)(\d)0s$')
YEAR = re.compile(r'^(19[5-9]\d|20[0-3]\d)$')
SMALL_PT = {'de', 'do', 'da', 'dos', 'das', 'e', 'com', 'sem', 'por', 'no', 'na'}


def _color(tok):
    """'blk' -> [COLOR], 'bludk' -> [cor + tom], 'blkwht' -> [cor, cor]; None se não for cor."""
    if tok in COLOR:
        return [(COLOR[tok], None)]
    for i in (3, 4):
        base, rest = tok[:i], tok[i:]
        if base in COLOR and rest in SHADE:
            return [(COLOR[base], SHADE[rest])]
    if len(tok) % 3 == 0 and len(tok) > 3:
        parts = [tok[i:i + 3] for i in range(0, len(tok), 3)]
        if all(p in COLOR for p in parts):
            return [(COLOR[p], None) for p in parts]
    return None


def _join(words, conj):
    words = list(dict.fromkeys(w for w in words if w))
    if len(words) <= 1:
        return ''.join(words)
    return ', '.join(words[:-1]) + f' {conj} ' + words[-1]


def _plural_pt(w):
    if w.endswith('l'):
        return w[:-1] + 'is'
    if w.endswith('m'):
        return w[:-1] + 'ns'
    if w[-1] in 'aeoô' and w not in ('Cinza', 'Rosa', 'Laranja', 'Creme', 'Turquesa'):
        return w + 's'
    return w


@functools.lru_cache(maxsize=None)
def pretty(name, lang='pt'):
    toks = [t for t in name.lower().split('_') if t]
    noun = None
    used = set()
    for i in range(len(toks) - 1):  # par de tokens primeiro (basketball_jersey, hat_baseball...)
        if (toks[i], toks[i + 1]) in PAIR:
            noun = PAIR[(toks[i], toks[i + 1])]
            used.update((i, i + 1))
            break
    if noun is None:
        for i, t in enumerate(toks):
            if t in NOUN:
                noun = NOUN[t]
                used.add(i)
                break
    if noun is None and 'business' in toks:
        noun = BUSINESS
    if noun is None:
        noun = (toks[0].title() if toks else name, 'm', toks[0].title() if toks else name)
        used.add(0)
    pt_noun, gender, en_noun = noun
    fem, plural = gender.startswith('f'), gender.endswith('p')
    brands, teams, colors, mods, years, extra = [], [], [], [], [], []
    for i, t in enumerate(toks):
        if i in used:
            continue
        if t in NOUN and t not in ('short', 'track', 'warmup'):
            continue  # segunda palavra de peça (ex.: hoodie_jacket) não repete
        c = _color(t)
        if c:
            colors.extend(c)
        elif t in BRAND:
            if BRAND[t]:
                brands.append(BRAND[t])
        elif t in TEAM:
            teams.append(TEAM[t])
        elif t in MOD:
            mods.append(MOD[t])
        elif DECADE.match(t):
            m = DECADE.match(t)
            years.append(f'Anos {m.group(2)}0' if lang == 'pt' else f"'{m.group(2)}0s")
        elif YEAR.match(t):
            years.append(t)
        elif t in NOISE or t.isdigit() or re.fullmatch(r'\d+[a-z]?', t) or len(t) <= 2:
            continue
        else:
            extra.append(t.title())
    SLEEVE = ('Short-Sleeve', 'Long-Sleeve', 'Sleeveless')
    mods.sort(key=lambda m: m[2] in SLEEVE)  # manga por último (pt) / colado no nome da peça (en)
    if lang == 'en':
        cw = []
        for (m_, f_, en), sh in colors:
            cw.append(f'{sh[1]} {en}' if sh else en)
        parts = brands + teams + [m[2] for m in mods if m[2] not in ('Left', 'Right') + SLEEVE] + \
            ([_join(cw, 'and')] if cw else []) + [m[2] for m in mods if m[2] in SLEEVE] + [en_noun]
        side = [m[2] for m in mods if m[2] in ('Left', 'Right')]
        s = ' '.join(p for p in parts if p)
        tail = side + years + extra
    else:
        cw = []
        for (m_, f_, en), sh in colors:
            w = f_ if fem else m_
            if plural:
                w = _plural_pt(w)
            cw.append(f'{w}-{sh[0]}' if sh and '-' not in w else (f'{w} {sh[0]}' if sh else w))
        adj = []
        for m_, f_, en in mods:
            w = f_ if fem else m_
            if plural and m_ != f_ and not w.startswith(('de ', 'com ', 'sem ', 'por ')):
                w = _plural_pt(w)
            adj.append(w)
        s = ' '.join([pt_noun] + brands + teams + ([_join(cw, 'e')] if cw else []) + adj)
        tail = years + extra
    ws = s.split(' ')  # tira palavra repetida seguida (ex.: Jeans Jeans)
    s = ' '.join(w for i, w in enumerate(ws) if i == 0 or w.lower() != ws[i - 1].lower())
    if tail:
        s += '  ·  ' + ' '.join(tail)
    if lang == 'pt':
        s = ' '.join(w if w in SMALL_PT else w[:1].upper() + w[1:] for w in s.split(' '))
    return s


def _plain(s):
    return ''.join(c for c in unicodedata.normalize('NFD', s.lower()) if unicodedata.category(c) != 'Mn')


@functools.lru_cache(maxsize=None)
def search_text(name):
    """Código + nome em pt + nome em en, minúsculo e sem acento (para buscar em qualquer idioma)."""
    return _plain(name.replace('_', ' ') + ' ' + pretty(name, 'pt') + ' ' + pretty(name, 'en'))


def plain(s):
    return _plain(s)


if __name__ == '__main__':
    import sys
    sys.stdout.reconfigure(errors='replace')
    for n in sys.argv[1:]:
        print(n, '|', pretty(n, 'pt'), '|', pretty(n, 'en'))
