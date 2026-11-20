import textwrap

def wrap_bullet(text, max_chars):
    lines = []
    for raw_line in text.split('\n'):
        if not raw_line.strip():
            continue
        if raw_line.startswith('• '):
            w = textwrap.fill(raw_line[2:], width=max_chars, subsequent_indent='  ')
            lines.append('• ' + w)
        elif raw_line.startswith('  - '):
            w = textwrap.fill(raw_line[4:], width=max_chars - 2, subsequent_indent='    ')
            lines.append('  - ' + w)
        elif raw_line.startswith('- '):
            w = textwrap.fill(raw_line[2:], width=max_chars, subsequent_indent='  ')
            lines.append('- ' + w)
        else:
            w = textwrap.fill(raw_line, width=max_chars)
            lines.append(w)
    return '\n'.join(lines)

s = "Across OECD and North American markets, smartphone penetration exceeds 88%. Organic subscriber growth has slowed to <1.5% CAGR. Carrier growth is strictly a zero-sum game of switching and poaching competitor subscribers."
print(wrap_bullet(s, 60))
