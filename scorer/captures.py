"""Digests of the original Gambatte diagnostic captures.

The optional check fetches the source bytes and verifies the small index.
The regular sweep requires no extra downloads.
"""
from hashlib import sha256
from subprocess import check_output

URL = 'https://raw.githubusercontent.com/pokemon-speedrunning/gambatte-core/d819bad196942db6bc31fd4196b911584c415594/test/hwtests/'
CAPTURES = {
    'fexx_ffxx_dumper_cgb': (512, '59de574927da25369906466b780dc3836fa1b55835ba646bde44c74e7f90d15d'),
    'fexx_ffxx_dumper_dmg08': (512, '1f0e7e3a9b26e3b8df469c54cfe914a313de19157aecb94dc39595c7dcbac23a'),
    'fexx_read_reset_set_dumper_cgb': (768, '315e1141acfbd8e11e45aa2d5fe6c5127bd597a05b2a669d9798870fa9226b66'),
    'fexx_read_reset_set_dumper_dmg08': (768, '89ef8e79c0568e00d1e19ab8c7526d6848f970e5620f1d08bbc62b7fc99f7c3b'),
    'ioregs_reset_dumper_cgb': (128, '376a3010c602a2b88fae6b35d18117077e54193187837e511e8e7139145f8cdc'),
    'ioregs_reset_dumper_dmg08': (128, 'ba8e612e272399e75481237fa32ce5dbe6a4b1f541eb899167d7871b3b29e615'),
    'vram_dumper_cgb': (16384, 'c1519d75a8530fde1a449d4755c88f44efa2669a5eeab0af63ae75c51cf5bf70'),
    'vram_dumper_dmg08': (16384, 'fa59ec2b455a74403ba450e65650a5bef0579ca906fa9c442910b13b68d1d4ad'),
    'wram_dumper_cgb': (32768, 'eec165301cc5cb0def4c45372601679b46d37c8ee2a2da74d3caddb219b02f6e'),
    'wram_dumper_dmg08': (32768, '7e61bddb1ad17637da2f761e334b3b56a87628824f29657c54a5a4cc0511533a'),
}


DMA = {
    'oamdma_src80_oambusy_dumper_1': (160, '3126a118b00236d78733263f8536a9625e88be76646151e7dedb3ba3e08b5e38', '3126a118b00236d78733263f8536a9625e88be76646151e7dedb3ba3e08b5e38'),
    'oamdma_src80_oambusy_dumper_1_dmg08': (160, 'd46b525c49255e7b5132fcd7985e7976a2baef4c0e80af1324a363e0512b0e92', 'd46b525c49255e7b5132fcd7985e7976a2baef4c0e80af1324a363e0512b0e92'),
    'oamdma_srcC0_oambusy_dumper_1': (160, '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719', '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719'),
    'oamdmasrc8000_gdmasrcC000_2xgdmalen09_oamdumper_1': (160, 'ae99424650c2aa40c5794fcf921efa8cca8c5cb6967d09aae52b24b72f918747', 'ae99424650c2aa40c5794fcf921efa8cca8c5cb6967d09aae52b24b72f918747'),
    'oamdmasrc8000_gdmasrcC000_2xgdmalen09_vramdumper_1': (160, '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719', '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719'),
    'oamdmasrcC000_gdmasrc0000_gdmalen04_oamdumper_1': (256, '47dd4ffdae2e8ee29f38cfec0c2e08d8eaa76de20ff713046a45c240901558b0', 'cefea0d8601cae55ffc715965806a9b3641944359c39591501391ae125298c71'),
    'oamdmasrcC000_gdmasrc0000_gdmalen04_oamdumper_ds_1': (256, 'bb1a8b5c791bc17e6e541cfc9666b7f9ef98036a1bdb43417c58547b111b2eec', '3070f1315c6236c6d93929570c905bfcf810c5cf758f0244c6f4adfcda9fe294'),
    'oamdmasrcC000_gdmasrc0000_gdmalen13_oamdumper_ds_1': (256, 'fa1f8c9914c1bd7a0bfc724b33be88cfcbdf937b91708a814ea4c0acdc761a70', '1c050388792eca8c36509dea1a3f498d0b993ea2a9142ac17aadc9b865e8cd88'),
    'oamdmasrcC000_gdmasrc0000_gdmalen13_vramdumper_ds_1': (512, 'c38b9187763c3492ae0a4a5d8c1265f28399738b05609a20098d3d62c31c9afe', '76e06b94261837745199fcf71becc74fc660839a8b3e6a0a985463ecff8d611c'),
    'oamdmasrcC000_gdmasrcC000_2xgdmalen09_oamdumper_1': (160, '37ceaba6e122b008ce96f662d8806d90cffe59537a36a4c2a943b254ead4a666', '37ceaba6e122b008ce96f662d8806d90cffe59537a36a4c2a943b254ead4a666'),
    'oamdmasrcC000_gdmasrcC000_2xgdmalen09_vramdumper_1': (160, '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719', '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719'),
    'oamdmasrcC000_gdmasrcC000_gdmalen09_oamdumper_1': (160, '9fe09e1841f99d2fdef37ce0964b043eebe7264e3d8bf32f63ee290c9229a8b7', '9fe09e1841f99d2fdef37ce0964b043eebe7264e3d8bf32f63ee290c9229a8b7'),
    'oamdmasrcC000_gdmasrcC000_gdmalen09_vramdumper_1': (160, '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719', '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719'),
    'oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_1': (256, 'ee33d76f499a5b3fca0c331546c226b7d8e31c3a8ff590c046895e23b9018e0c', '261e196c0a364be77151ae03d735f681d8a46722d552cd53f9ebef3486707ca4'),
    'oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_2': (256, '047b7bd2b6d406a034aebe7770304870349f48c12aa4805b02337f74ff656e13', '17cdcbe3ac67eee4022038c9babeee34e096a0d460ed465fe7168e0f3685ffa0'),
    'oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_1': (256, '9d859d1fcc87ad4d11cd166b06a71debaeffd417453bceba3dffe684e7045666', 'b198ef49c9557d799698db9396ec8a23cfd42a58209cc557963d7cb5181826d8'),
    'oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_2': (256, '567cfadb95a73833bfc6da63d7b6e8d7b2396a84c021fb11a8c2232c8a689530', 'aa504f88773596c95646e61c053a8299f7daf7e3ecd84e3fe030197d93588394'),
    'oamdmasrcC000_gdmasrcC000_gdmalen13_oamdumper_ds_3': (256, 'b6174feebc45a67e4a0bf5a6ce48dafd6d1e82faea61c23f4d7b86fe27452ac5', 'a6a706149877fd55994d0a1447f6586e0d7a63eb9158d977b188117a995a6b4d'),
    'oamdmasrcC000_gdmasrcC000_gdmalen13_vramdumper_1': (512, 'e3d5ea9e7ff0cb7c93af308a9ea94b01943fcfd4d6d9182eba578b265b5e2493', '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719'),
    'oamdmasrcC000_gdmasrcC000_gdmalen13_vramdumper_ds_1': (512, 'e3d5ea9e7ff0cb7c93af308a9ea94b01943fcfd4d6d9182eba578b265b5e2493', '448ebbc9e1a31220a2f3830c18eef61b9bd070e5084b7fa2a359fe729184c719'),
    'oamdmasrcC000_gdmasrcC0F0_gdmalen13_oamdumper_1': (256, 'fdf9cfa681e25fa98a3686ad92845998596f07edeee0baa79bf5cfe6adcd5b9e', '3ebf511561767544049e07bc9e6c4166b61a13652259da79fcc71292f67c6b15'),
    'oamdmasrcC000_gdmasrcC0F0_gdmalen13_vramdumper_1': (512, '775e14445f59b83607784ca02e19b4404f23bc0046600e87c3bd1ce42003b26d', '72aea632e4374556c1436cd9fb154fd783d9af552d12572e2c2b1ef2561d1b12'),
}


if __name__ == '__main__':
    for source, table, suffix in [('', CAPTURES, '.bin'), ('oamdma/', DMA, '.dump')]:
        for name, info in table.items():
            data = check_output(['curl', '--retry', '3', '-fsSL', URL + source + name + suffix])
            found = (len(data), sha256(data).hexdigest())
            if suffix == '.dump':
                found += (sha256(data[:160]).hexdigest(),)
            if found != info:
                raise SystemExit('Capture changed ' + name)
            print(name, *info)
