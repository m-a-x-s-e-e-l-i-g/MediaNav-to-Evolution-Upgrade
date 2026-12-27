/* Freestanding MIPS leaf. Tokens are supplied by the PE builder.
 * Each two-bit field is 0 absent, 1 expected, 2 alternate, 3 unknown.
 * Higher flags report malformed/ambiguous input, never any raw text. */
typedef unsigned char byte;
typedef unsigned int word;

static inline __attribute__((always_inline))
word token(byte *line, unsigned length, const byte *table) {
    for (word id = 1; *table; ++id) {
        word i = 0;
        while (table[i]) ++i;
        if (length == i) {
            word k = 0;
            while (k < i && table[k] == line[k]) ++k;
            if (k == i) return id;
        }
        table += i + 1;
    }
    return 0;
}

word profile(const byte *buf, word size, const byte *table, byte *line) {
    word flags = 0, section = 0, stride = 1, pos = 0;
    if (size >= 2 && buf[0] == 255 && buf[1] == 254) {
        stride = pos = 2;
        if (size & 1) return 256;
    } else if (size >= 3 && buf[0] == 239 && buf[1] == 187 && buf[2] == 191)
        pos = 3;
    while (pos < size) {
        word n = 0, comment = 0;
        while (pos < size) {
            word c = buf[pos];
            if (stride == 2 && buf[pos+1]) c = 255;
            pos += stride;
            if (!c) return 256;
            if (c == 10 || c == 13) break;
            if (comment || c == ';' || c == '#') {
                comment = 1;
                continue;
            }
            if (c == 9) c = ' ';
            if (c == ' ' && !n) continue;
            if (c >= 'A' && c <= 'Z') c += 32;
            if (n < 192) line[n++] = c;
            else flags |= 128;
        }
        while (n && line[n-1] == ' ') --n;
        if (!n) continue;
        if (line[0] == '[') {
            section = token(line, n, table);
            if (line[n-1] != ']') flags |= 128;
            continue;
        }
        word sep = 0;
        while (sep < n && line[sep] != '=') ++sep;
        if (sep == n) { flags |= 128; continue; }
        word start = sep + 1;
        while (sep && line[sep-1] == ' ') --sep;
        while (start < n && line[start] == ' ') ++start;
        if (start + 1 < n && line[start] == '"' && line[n-1] == '"') {
            ++start;
            --n;
        }
        word key = token(line, sep, table);
        word value = token(line+start, n-start, table);
        word shift, field;
        if (section == 1 && key == 4) {
            shift = 0;
            field = value == 7 ? 1 : 3;
#if MAX_REVISION >= 62
            if (value == 12) field = 2;  /* android */
#endif
        } else if (section == 2 && key == 5) {
            shift = 2;
            field = value == 8 ? 1 : value == 9 ? 2 : 3;
        } else if (section == 3 && key == 6) {
            shift = 4;
            field = value == 10 ? 1 : value == 11 ? 2 : 3;
        } else continue;
        if (flags & (3u << shift)) flags |= 64;
        flags = (flags & ~(3u << shift)) | (field << shift);
    }
    return flags;
}
