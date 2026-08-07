"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";

const conversations = [
  "Đăng ký khách Shipper",
  "Hẹn thợ sửa ống nước",
  "Khách đến chơi qua đêm",
];

function Icon({ name, className = "size-5" }: { name: string; className?: string }) {
  const paths: Record<string, React.ReactNode> = {
    edit: <><path d="M12 20h9"/><path d="M16.5 3.5a2.12 2.12 0 0 1 3 3L8 18l-4 1 1-4Z"/></>,
    menu: <><path d="M4 6h16M4 12h16M4 18h16"/></>,
    close: <><path d="m6 6 12 12M18 6 6 18"/></>,
    share: <><circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="m8.6 10.5 6.8-4M8.6 13.5l6.8 4"/></>,
    download: <><path d="M12 3v12m0 0 4-4m-4 4-4-4M4 18v3h16v-3"/></>,
    mic: <><rect x="9" y="2" width="6" height="12" rx="3"/><path d="M5 10a7 7 0 0 0 14 0M12 17v4"/></>,
    send: <><path d="M12 19V5m0 0-6 6m6-6 6 6"/></>,
    more: <><circle cx="5" cy="12" r="1" fill="currentColor"/><circle cx="12" cy="12" r="1" fill="currentColor"/><circle cx="19" cy="12" r="1" fill="currentColor"/></>,
    grid: <><rect x="4" y="4" width="6" height="6"/><rect x="14" y="4" width="6" height="6"/><rect x="4" y="14" width="6" height="6"/><rect x="14" y="14" width="6" height="6"/></>,
    history: <><path d="M3 12a9 9 0 1 0 3-6.7L3 8"/><path d="M3 3v5h5M12 7v5l3 2"/></>,
    user: <><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></>,
    globe: <><circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/></>,
    logout: <><path d="M10 5H5v14h5M14 8l4 4-4 4M8 12h10"/></>,
  };

  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

function QRCodeMock() {
  const pattern = [
    "111111100101011111111", "100000101101010000001", "101110100111010111101",
    "101110101001010111101", "101110100111010111101", "100000101010010000001",
    "111111101010111111111", "000000001101000000000", "110101110011101011001",
    "001011001101011100110", "111101110011110111101", "010010001110010010010",
    "101111111001111010111", "000000001110001010010", "111111101011101110101",
    "100000100110001010010", "101110101111111011111", "101110100010100010100",
    "101110101111111110111", "100000101000001000010", "111111101101111011111",
  ];

  return (
    <svg id="vkeeper-pass-qr" viewBox="0 0 21 21" className="size-[126px]" aria-label="Mã QR VK-8829" role="img" shapeRendering="crispEdges">
      <rect width="21" height="21" fill="white" />
      {pattern.flatMap((row, y) => [...row].map((cell, x) => cell === "1" ? <rect key={`${x}-${y}`} x={x} y={y} width="1" height="1" fill="black" /> : null))}
    </svg>
  );
}

const PASS_ID = "VK-8829";
const PASS_TITLE = "Mã vào cửa #VK-8829";
const PASS_HOLDER = "Chị Huyền";
const PASS_VALIDITY = "Hôm nay 20:00";
const PASS_SHARE_TEXT = "Mã vào cửa #VK-8829 của Chị Huyền, hiệu lực hôm nay lúc 20:00.";
const PASS_FILE_NAME = "VKeeper-VK-8829.svg";

function getQrSvgString(): string | null {
  const svg = document.getElementById("vkeeper-pass-qr");
  if (!svg) return null;
  // Clone để tránh mutate DOM và đảm bảo xmlns đúng cho file standalone
  const clone = svg.cloneNode(true) as SVGSVGElement;
  clone.setAttribute("xmlns", "http://www.w3.org/2000/svg");
  return new XMLSerializer().serializeToString(clone);
}

function downloadQrFile() {
  const svgString = getQrSvgString();
  if (!svgString) return;
  const blob = new Blob([svgString], { type: "image/svg+xml;charset=utf-8" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = PASS_FILE_NAME;
  // Phải append vào DOM trước khi click, nếu không một số trình duyệt sẽ không fire download
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  // Giải phóng URL sau một nhịp để trình duyệt kịp xử lý
  setTimeout(() => URL.revokeObjectURL(url), 0);
}

function sharePass() {
  const svgString = getQrSvgString();
  if (!svgString) return;

  // Trường hợp tốt nhất: Web Share API + file đính kèm (mobile + một số desktop)
  if (typeof navigator !== "undefined" && typeof navigator.share === "function") {
    const file = new File([svgString], PASS_FILE_NAME, { type: "image/svg+xml" });
    const nav = navigator as Navigator & {
      canShare?: (data: ShareData) => boolean;
    };
    if (typeof nav.canShare === "function" && nav.canShare({ files: [file] })) {
      navigator.share({
        title: PASS_TITLE,
        text: PASS_SHARE_TEXT,
        files: [file],
      }).catch(() => {
        // User hủy hoặc lỗi → rơi xuống fallback download
        downloadQrFile();
      });
      return;
    }
    // Fallback: share text only qua navigator.share
    navigator.share({ title: PASS_TITLE, text: PASS_SHARE_TEXT }).catch(() => {
      downloadQrFile();
    });
    return;
  }

  // Fallback cuối: tải file QR xuống. Clipboard bị hạn chế (cần HTTPS + user gesture),
  // không đáng tin nên chọn download file cho an toàn.
  downloadQrFile();
}

function PassCard() {
  return (
    <article className="mt-6 w-full max-w-[520px] overflow-hidden rounded-[22px] border border-[#dde2e8] bg-white shadow-[0_1px_3px_rgba(15,23,42,.08)]">
      <header className="flex items-center gap-4 border-b border-[#eef0f3] px-7 py-6">
        <div className="flex size-[54px] shrink-0 items-center justify-center rounded-full bg-[#dbeafe] text-xl font-bold text-[#1769e8]">CH</div>
        <div className="min-w-0 flex-1">
          <h2 className="text-[21px] font-bold text-[#101828]">{PASS_HOLDER}</h2>
          <p className="text-[16px] text-[#667085]">0987 867 292 <span aria-hidden="true">•</span> {PASS_VALIDITY}</p>
        </div>
        <span className="rounded-md bg-[#dbeafe] px-3 py-2 text-xs font-bold text-[#1769e8]">HIỆU LỰC</span>
      </header>
      <div className="flex flex-col items-center px-7 pb-7 pt-8">
        <div className="rounded-2xl border border-[#dde2e8] bg-white p-3 shadow-sm"><QRCodeMock /></div>
        <span className="mt-4 text-xs font-bold tracking-wide text-[#98a2b3]">MÃ VÀO CỬA</span>
        <strong className="mt-1 text-[27px] tracking-wide text-[#1f72ed]">#{PASS_ID}</strong>
        <div className="mt-10 grid w-full grid-cols-2 gap-3">
          <button onClick={sharePass} className="flex h-[68px] items-center justify-center gap-3 rounded-2xl border border-[#dde2e8] bg-white text-lg font-medium text-[#182230] transition hover:bg-slate-50"><Icon name="share" /> Chia sẻ</button>
          <button onClick={downloadQrFile} className="flex h-[68px] items-center justify-center gap-3 rounded-2xl bg-[#2176e9] text-lg font-medium text-white transition hover:bg-[#1769d5]"><Icon name="download" /> Tải xuống</button>
        </div>
      </div>
    </article>
  );
}

export function ResidentChat() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [accountOpen, setAccountOpen] = useState(false);
  const [message, setMessage] = useState("");

  const submit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setMessage("");
  };

  return (
    <main className="flex h-dvh overflow-hidden bg-white text-[#101828]">
      {sidebarOpen && <button className="fixed inset-0 z-20 bg-black/30 lg:hidden" aria-label="Đóng menu" onClick={() => setSidebarOpen(false)} />}
      <aside className={`fixed inset-y-0 left-0 z-30 flex w-[438px] max-w-[88vw] flex-col border-r border-[#e5e7eb] bg-[#fbfbfc] transition-transform lg:static lg:translate-x-0 ${sidebarOpen ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="p-7 pb-5">
          <div className="flex h-16 items-center gap-3 rounded-2xl border border-[#dfe3e8] bg-white px-5 shadow-sm">
            <div className="flex size-7 items-center justify-center rounded-lg bg-[#101828] text-sm font-bold text-white">V</div>
            <strong className="text-lg text-[#101828]">VKeeper Agent</strong>
            <button className="ml-auto text-[#98a2b3] hover:text-slate-700" aria-label="Cuộc trò chuyện mới"><Icon name="edit" /></button>
            <button className="text-[#98a2b3] lg:hidden" aria-label="Đóng menu" onClick={() => setSidebarOpen(false)}><Icon name="close" /></button>
          </div>
        </div>
        <p className="px-7 text-sm font-bold tracking-wider text-[#98a2b3]">HÔM NAY</p>
        <nav className="mt-5 space-y-2 px-4" aria-label="Lịch sử hội thoại">
          {conversations.map((item, index) => <button key={item} className={`w-full rounded-2xl px-4 py-4 text-left text-[17px] ${index === 0 ? "bg-[#f0f1f3]" : "hover:bg-[#f5f5f6]"}`}>{item}</button>)}
        </nav>
        <div className="relative mt-auto border-t border-[#e5e7eb]">
          {accountOpen && (
            <div className="absolute bottom-[86px] left-4 right-4 overflow-hidden rounded-2xl border border-[#dfe3e8] bg-white py-2 shadow-[0_8px_24px_rgba(15,23,42,.14)]">
              <button className="flex w-full items-center gap-4 px-5 py-3.5 text-left text-sm hover:bg-slate-50"><Icon name="grid" className="size-4 text-[#667085]" />Quản lý mã</button>
              <Link href="/resident/access-history" className="flex items-center gap-4 px-5 py-3.5 text-sm hover:bg-slate-50"><Icon name="history" className="size-4 text-[#667085]" />Lịch sử ra vào</Link>
              <Link href="/profile" className="flex items-center gap-4 px-5 py-3.5 text-sm hover:bg-slate-50"><Icon name="user" className="size-4 text-[#667085]" />Thông tin cá nhân</Link>
              <button className="flex w-full items-center gap-4 border-y border-[#eef0f3] bg-[#f7f7f8] px-5 py-3.5 text-left text-sm"><Icon name="globe" className="size-4 text-[#667085]" />Ngôn ngữ (VI)</button>
              <Link href="/login" className="mt-1 flex items-center gap-4 px-5 py-3.5 text-sm text-red-600 hover:bg-red-50"><Icon name="logout" className="size-4" />Đăng xuất</Link>
            </div>
          )}
          <button onClick={() => setAccountOpen((open) => !open)} aria-expanded={accountOpen} className="flex h-[98px] w-full items-center px-7 text-left hover:bg-[#f7f7f8]">
            <div className="flex size-11 items-center justify-center rounded-full bg-[#dbeafe] font-bold text-[#1769e8]">TH</div>
            <strong className="ml-4 text-[17px]">Nguyễn Thu Hà</strong>
            <span className="ml-auto text-[#667085]"><Icon name="more" /></span>
          </button>
        </div>
      </aside>

      <section className="relative flex min-w-0 flex-1 flex-col bg-white">
        <button className="absolute left-4 top-4 z-10 rounded-xl border border-slate-200 bg-white p-2 shadow-sm lg:hidden" aria-label="Mở menu" onClick={() => setSidebarOpen(true)}><Icon name="menu" /></button>
        <div className="flex-1 overflow-y-auto px-4 pb-40 pt-10 sm:px-8 lg:px-10">
          <p className="text-center text-sm font-medium text-[#98a2b3]">Hôm nay, 10:15</p>
          <div className="mx-auto mt-8 max-w-[1440px]">
            <div className="ml-auto max-w-[605px] rounded-[22px] bg-[#f2f3f5] px-5 py-5 text-[19px] leading-8">Hãy tạo mã qr vào cho Chị huyền số điện thoại<br className="hidden sm:block" /> 0987867292 vào lúc 8h tối nay</div>
            <div className="mt-9 flex max-w-[920px] items-start gap-5">
              <div className="flex size-11 shrink-0 items-center justify-center rounded-full bg-[#101828] text-xl font-bold text-white">V</div>
              <div className="min-w-0 flex-1">
                <p className="text-[19px] leading-7">Đã tạo mã QR vào cho Chị Huyền có số điện thoại 0987867292 vào lúc 8h tối nay. Bạn có thể chia sẻ mã này cho khách.</p>
                <PassCard />
              </div>
            </div>
          </div>
        </div>

        <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-white via-white to-white/0 px-4 pb-5 pt-10 sm:px-8">
          <form onSubmit={submit} className="mx-auto flex h-[78px] max-w-[1038px] items-center rounded-[34px] border border-[#dde2e8] bg-[#f7f7f8] px-5 shadow-sm">
            <input value={message} onChange={(event) => setMessage(event.target.value)} className="min-w-0 flex-1 bg-transparent px-2 text-lg text-[#344054] outline-none placeholder:text-[#667085]" placeholder="Nhắn tin cho VKeeper Agent..." aria-label="Tin nhắn" />
            <button type="button" className="mr-5 text-[#667085]" aria-label="Ghi âm"><Icon name="mic" className="size-6" /></button>
            <button type="submit" className="flex size-[54px] shrink-0 items-center justify-center rounded-full bg-black text-white transition hover:bg-slate-800" aria-label="Gửi tin nhắn"><Icon name="send" className="size-6" /></button>
          </form>
          <p className="mx-auto mt-3 max-w-[1038px] text-center text-sm text-[#98a2b3]">VKeeper Agent có thể nhầm lẫn. Hãy kiểm tra lại thông tin đăng ký.</p>
        </div>
      </section>
    </main>
  );
}
