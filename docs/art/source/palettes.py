# Shared palette definitions for the CV game style frames
UI = {'ink':'#16141c','shadow':'#3a3644','mid':'#8b8794','paper':'#f4efe2','white':'#ffffff',
      'gold':'#d6ae68','gold_lt':'#ecce8c','navy':'#1d2b5a','navy_dk':'#141e40','red':'#c8283c'}
SKIN = [('#f2c7a5','#d9a07e'),('#d9a07e','#b97b58'),('#a8684a','#844c34'),('#7a4a32','#5c3524')]
LEVELS = {
 'Hub map':      {'sea':'#3a78b8','sea_dk':'#2f66a0','land':'#8cc46a','land_dk':'#6fae55','hills':'#5d9446','sand':'#e8d8a0','pin':'#c8283c','path':'#f4efe2'},
 'Background':   {'sky':'#7fd0f0','sky_lt':'#b8e8f8','brick':'#b5473a','brick_dk':'#8a3030','brick_lt':'#d9735a','stone':'#f0dfb8','tree':'#4caf50','tree_dk':'#2f7d3b','road':'#3b3b46','window':'#7ec8e3','tower':'#5a6c9a'},
 'Football':     {'pitch_a':'#3f9b3f','pitch_b':'#4aa84a','pitch_dk':'#2e7a32','line':'#eef4e6','first_down':'#f2d03b','scrimmage':'#3b6bd6','stand':'#5a5c66','stand_dk':'#4b4d55','night_a':'#2f7a35','night_sky':'#10162e'},
 'Military':     {'grass':'#5e8c4a','grass_lt':'#7aa65a','grass_dk':'#3f6b3a','slate':'#6e7a80','slate_dk':'#4b565c','wall':'#8d8a80','mud':'#6b4f36','mist':'#c7d0d2','rain':'#d8e4ea','camo_a':'#a39572','camo_b':'#7d7352','camo_c':'#5e5a3e','camo_d':'#6b513a','ops_bg':'#0f1a2b','ops_panel':'#1d2c44','screen_cyan':'#3fd0e0','screen_green':'#5ee07a','screen_amber':'#f0b43c'},
 'PA Consulting':{'wall':'#f6f7f9','wall_dk':'#dde2e8','wood':'#c9a27a','wood_dk':'#a47d57','window':'#bfe4f7','plant':'#4caf6a','plant_dk':'#2f8a4f','carpet':'#9aa6b2','note_yellow':'#ffe066','note_pink':'#ff9fbf','note_blue':'#8fd0ff','note_green':'#a8e6a3','accent':'#1fa39a','suit':'#24304f'},
}
TEAMS = {  # football kits: helmet, helmet shade, trim, jersey, jersey shade, pants, pants shade, socks
 'GB':  dict(H='#f4f4f4',h='#c9ccd4',T='#ffffff',J='#c8102e',j='#96101f',P='#223050',p='#18223a',K='#f4f4f4'),
 'SWE': dict(H='#f2c230',h='#c99a1c',T='#f2c230',J='#2a5db0',j='#1f4687',P='#2a5db0',p='#1f4687',K='#f2c230'),
 'RUS': dict(H='#f4f4f4',h='#c9ccd4',T='#c03030',J='#f4f4f4',j='#c9ccd4',P='#2a4ea0',p='#1f3b7a',K='#c03030'),
 'FIN': dict(H='#1f4fa0',h='#173c7a',T='#1f4fa0',J='#f4f4f4',j='#c9ccd4',P='#1f4fa0',p='#173c7a',K='#f4f4f4'),
}
def rgb(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16) for i in (0,2,4))

JACK = {'skin':'#e0a08a','skin_dk':'#c07f6c','skin_lt':'#f0bba3','hair':'#6a4e3e','hair_dk':'#4a362c','hair_lt':'#86654f',
        'tache':'#6e4534','eye':'#3a4a6a','mouth':'#8a4a3e',
        'gb_gold':'#c9a45c','helmet_scrim_a':'#6f6a48','helmet_scrim_b':'#5b4a36','face_cam_g':'#5e6b3e','face_cam_b':'#6b513a',
        'rifle':'#26262b','rifle_lt':'#45454d','glove':'#8a7556','boot':'#5b4634',
        'hoodie':'#8b8f9c','hoodie_dk':'#6b6f7c','jeans':'#3d5a80','jeans_dk':'#2c4466','trainer':'#f4f4f4','sole':'#9aa0ac',
        'suit':'#24304f','suit_dk':'#1a2440','shirt':'#f7f7f4','shoe':'#1a1a1e'}
