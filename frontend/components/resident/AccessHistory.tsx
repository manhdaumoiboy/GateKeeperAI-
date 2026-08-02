"use client";

import Link from "next/link";
import { useState } from "react";

type HistoryItem = {
  name: string;
  detail: string;
  time: string;
};

type HistoryGroup = {
  label: string;
  items: HistoryItem[];
};

const initialGroups: HistoryGroup[] = [
  {
    label: "HÔM NAY, 28/07",
    items: [
      { name: "Trần Minh Quân", detail: "Khách đến chơi • Cổng chính A", time: "19:05" },
      { name: "Lê Hoàng", detail: "Gia sư • Cổng phụ B", time: "19:20" },
    ],
  },
  {
    label: "HÔM QUA, 27/07",
    items: [{ name: "Nguyễn Thu Hà", detail: "Chủ hộ • Cổng chính A", time: "18:30" }],
  },
];

const olderGroup: HistoryGroup = {
  label: "26/07",
  items: [
    { name: "Vũ Đình Nam", detail: "Thành viên • Cổng chính A", time: "08:12" },
    { name: "Phạm Anh Tú", detail: "Giao hàng • Cổng phụ B", time: "16:45" },
  ],
};

function Icon({ name, className = "size-4" }: { name: string; className?: string }) {
  const paths: Record<string, React.ReactNode> = {
    arrow: <path d="m15 18-6-6 6-6M9 12h11" />,
    calendar: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18" /></>,
    filter: <path d="M4 5h16l-6 7v5l-4 2v-7Z" />,
    enter: <><path d="M10 5H5v14h5M14 8l4 4-4 4M8 12h10" /></>,
    chevron: <path d="m9 18 6-6-6-6" />,
  };
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

export function AccessHistory() {
  const [filterOpen, setFilterOpen] = useState(false);
  const [showOlder, setShowOlder] = useState(false);
  const [onlyGuests, setOnlyGuests] = useState(false);
  const groups = showOlder ? [...initialGroups, olderGroup] : initialGroups;

  return (
    <main className="min-h-dvh bg-[#f8f9fa] text-[#182230]">
      <header className="sticky top-0 z-20 grid h-[52px] grid-cols-3 items-center border-b border-[#dfe3e8] bg-white px-3">
        <Link href="/resident" className="flex w-fit items-center gap-2 text-sm font-medium text-[#475467] hover:text-[#101828]"><Icon name="arrow" /> Quay lại Chat</Link>
        <h1 className="text-center text-[16px] font-bold">Lịch sử ra vào</h1>
      </header>

      <div className="mx-auto w-full max-w-[840px] px-4 pt-8 sm:pt-9">
        <div className="relative mb-4 flex justify-end gap-2">
          <button className="flex h-10 items-center gap-2 rounded-lg border border-[#dfe3e8] bg-white px-4 text-sm text-[#667085] shadow-sm hover:bg-slate-50"><Icon name="calendar" /> Tháng 7, 2026</button>
          <button onClick={() => setFilterOpen((open) => !open)} aria-expanded={filterOpen} className={`flex size-10 items-center justify-center rounded-lg border bg-white shadow-sm hover:bg-slate-50 ${filterOpen ? "border-blue-400 text-blue-600" : "border-[#dfe3e8] text-[#667085]"}`} aria-label="Bộ lọc"><Icon name="filter" /></button>
          {filterOpen && (
            <div className="absolute right-0 top-12 z-10 w-56 rounded-xl border border-[#dfe3e8] bg-white p-4 shadow-lg">
              <p className="mb-3 text-xs font-bold uppercase tracking-wide text-[#667085]">Hiển thị</p>
              <label className="flex cursor-pointer items-center justify-between text-sm"><span>Chỉ khách đến</span><input type="checkbox" checked={onlyGuests} onChange={(event) => setOnlyGuests(event.target.checked)} className="size-4 accent-blue-600" /></label>
            </div>
          )}
        </div>

        <section className="overflow-hidden rounded-[22px] border border-[#dfe3e8] bg-white shadow-sm">
          {groups.map((group) => {
            const items = onlyGuests ? group.items.filter((item) => !item.detail.startsWith("Chủ hộ") && !item.detail.startsWith("Thành viên")) : group.items;
            if (items.length === 0) return null;
            return (
              <div key={group.label}>
                <h2 className="border-y border-[#e8ebef] bg-[#f7f8f9] px-6 py-2.5 text-xs font-bold tracking-wide text-[#667085] first:border-t-0">{group.label}</h2>
                <div className="divide-y divide-[#eef0f3]">
                  {items.map((item) => (
                    <article key={`${group.label}-${item.name}`} className="flex min-h-[74px] items-center gap-4 px-6 py-3 transition hover:bg-[#fcfcfd]">
                      <span className="flex size-10 shrink-0 items-center justify-center rounded-full bg-[#ecfdf3] text-[#16a34a]"><Icon name="enter" className="size-5" /></span>
                      <div className="min-w-0 flex-1"><h3 className="truncate text-sm font-bold">{item.name}</h3><p className="mt-0.5 truncate text-xs text-[#667085]">{item.detail}</p></div>
                      <div className="text-right"><strong className="block text-sm">{item.time}</strong><span className="text-xs font-medium text-[#16a34a]">Đã vào</span></div>
                    </article>
                  ))}
                </div>
              </div>
            );
          })}
          <button onClick={() => setShowOlder((shown) => !shown)} className="flex h-14 w-full items-center justify-center gap-2 border-t border-[#e8ebef] bg-[#f8f9fa] text-sm font-medium text-[#475467] hover:bg-[#f2f4f7]">{showOlder ? "Thu gọn lịch sử" : "Xem thêm lịch sử"}<Icon name="chevron" className={`size-4 transition-transform ${showOlder ? "-rotate-90" : "rotate-90"}`} /></button>
        </section>
      </div>
    </main>
  );
}
