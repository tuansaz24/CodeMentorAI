/** Bỏ dấu và chữ hoa để gõ "tran duc" vẫn tìm ra "Trần Đức". */
export const searchable = (text: string): string =>
  text
    .normalize("NFD")
    .replace(/\p{Diacritic}/gu, "")
    .replace(/đ/gi, "d")
    .toLowerCase()
    .trim();
