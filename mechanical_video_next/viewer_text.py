"""Copy checks shared by the renderers that create visible text."""

import unicodedata


DISCLAIMER_PHRASES = ('示意', '僅供參考', '仅供参考', '僅作展示', '仅作展示',
                      '仅作演示', '僅作演示', '只作演示', '非實物還原', '非实物还原')


def check(text):
    compact = ''.join(char for char in unicodedata.normalize('NFKC', text) if char.isalnum())
    if any(phrase in compact for phrase in DISCLAIMER_PHRASES):
        raise ValueError(f'观众可见文字包含无信息量的免责声明：{text!r}')
