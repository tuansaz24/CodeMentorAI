import type { ComponentProps } from "react";

/** Bảng dữ liệu. Màn hình hẹp thì cuộn ngang trong khung, không đẩy cả trang. */
export function Table({ label, className = "", children, ...rest }: ComponentProps<"table"> & { label: string }) {
  return (
    <div className="overflow-x-auto rounded-sheet border border-rule bg-paper" tabIndex={0} role="region" aria-label={label}>
      <table className={`w-full border-collapse text-left ${className}`} {...rest}>
        {children}
      </table>
    </div>
  );
}

export const Th = ({ className = "", ...rest }: ComponentProps<"th">) => (
  <th scope="col" className={`border-b border-rule-strong px-4 py-2.5 font-semibold whitespace-nowrap ${className}`} {...rest} />
);

export const Td = ({ className = "", ...rest }: ComponentProps<"td">) => (
  <td className={`border-b border-rule px-4 py-3 align-top group-last:border-b-0 ${className}`} {...rest} />
);

export const Tr = ({ className = "", ...rest }: ComponentProps<"tr">) => <tr className={`group ${className}`} {...rest} />;
