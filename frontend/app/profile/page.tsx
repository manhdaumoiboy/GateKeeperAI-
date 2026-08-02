"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";

function Icon({ name, className = "size-5" }: { name: string; className?: string }) {
  const paths: Record<string, React.ReactNode> = {
    arrowLeft: <path d="m15 18-6-6 6-6M9 12h11" />,
    camera: <><path d="M14.5 5 13 3h-2L9.5 5H5a2 2 0 0 0-2 2v10a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2Z" /><circle cx="12" cy="12" r="3" /></>,
    user: <><circle cx="12" cy="8" r="4" /><path d="M4 21a8 8 0 0 1 16 0" /></>,
    shield: <path d="M12 3 5 6v5c0 4.6 3 8.4 7 10 4-1.6 7-5.4 7-10V6Zm-3 9 2 2 4-4" />,
    lock: <><rect x="5" y="10" width="14" height="11" rx="2" /><path d="M8 10V7a4 4 0 0 1 8 0v3M12 14v3" /></>,
    users: <><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" /><circle cx="9" cy="7" r="4" /><path d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" /></>,
    plus: <path d="M12 5v14M5 12h14" />,
    chevron: <path d="m9 18 6-6-6-6" />,
    check: <><circle cx="12" cy="12" r="9" fill="currentColor" stroke="none" /><path d="m8.5 12 2.2 2.2 4.8-5" stroke="white" /></>,
  };
  return <svg className={className} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">{paths[name]}</svg>;
}

const householdMembers = [
  { initials: "TH", name: "Nguyễn Thu Hà", detail: "Chủ hộ", current: true },
  { initials: "VN", name: "Vũ Đình Nam", detail: "Đang hoạt động" },
  { initials: "VM", name: "Vũ Minh Anh", detail: "Trẻ em • không QR" },
];

export default function ProfilePage() {
  const router = useRouter();
  const [saved, setSaved] = useState(false);

  const saveProfile = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSaved(true);
    window.setTimeout(() => setSaved(false), 2200);
  };

  return (
    <main className="min-h-dvh bg-[#f8f9fa] text-[#182230]">
      <header className="sticky top-0 z-10 grid h-[52px] grid-cols-3 items-center border-b border-[#dfe3e8] bg-white px-3 shadow-[0_1px_2px_rgba(15,23,42,.03)]">
        <button onClick={() => router.back()} className="flex w-fit items-center gap-2 text-sm font-medium text-[#475467] transition hover:text-[#101828]" aria-label="Quay lại"><Icon name="arrowLeft" className="size-4" /> Quay lại</button>
        <h1 className="text-center text-[15px] font-bold">Tài khoản</h1>
      </header>

      <div className="mx-auto w-full max-w-[864px] px-4 py-4 sm:py-5">
        <section className="flex flex-col items-center rounded-[22px] border border-[#dfe3e8] bg-white px-6 py-6 shadow-sm sm:flex-row sm:gap-6">
          <div className="relative shrink-0">
            <div className="flex size-24 items-center justify-center rounded-full bg-[#dbeafe] text-[30px] font-bold text-[#245bd7]">TH</div>
            <button className="absolute -bottom-0.5 -right-0.5 flex size-10 items-center justify-center rounded-full border border-[#dfe3e8] bg-white text-[#667085] shadow-sm hover:bg-slate-50" aria-label="Đổi ảnh đại diện"><Icon name="camera" className="size-4" /></button>
          </div>
          <div className="mt-4 text-center sm:mt-0 sm:text-left">
            <h2 className="text-[26px] font-bold tracking-tight">Nguyễn Thu Hà</h2>
            <p className="mt-1 text-[16px] text-[#667085]">Căn hộ A2-1508 <span aria-hidden="true">•</span> Phân khu Sapphire</p>
            <span className="mt-3 inline-flex items-center gap-1.5 rounded-full bg-[#e9f9ef] px-3 py-1 text-xs font-bold text-[#15803d]"><Icon name="check" className="size-3.5" /> CHỦ HỘ</span>
          </div>
        </section>

        <div className="mt-6 grid items-start gap-6 md:grid-cols-2">
          <section className="rounded-[22px] border border-[#dfe3e8] bg-white p-6 shadow-sm">
            <div className="mb-6 flex items-center gap-2.5"><Icon name="user" className="size-5 text-[#98a2b3]" /><h2 className="text-lg font-bold">Thông tin cơ bản</h2></div>
            <form onSubmit={saveProfile} className="space-y-4">
              <label className="block text-xs font-semibold text-[#667085]">Họ và tên<input defaultValue="Nguyễn Thu Hà" className="mt-1.5 h-[43px] w-full rounded-lg border border-[#d5dae1] bg-[#f8f9fa] px-4 text-sm text-[#344054] outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15" /></label>
              <label className="block text-xs font-semibold text-[#667085]">Số điện thoại<input type="tel" defaultValue="0901 234 567" className="mt-1.5 h-[43px] w-full rounded-lg border border-[#d5dae1] bg-[#f8f9fa] px-4 text-sm text-[#344054] outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15" /></label>
              <label className="block text-xs font-semibold text-[#667085]">Email<input type="email" defaultValue="thuha.nguyen@example.com" className="mt-1.5 h-[43px] w-full rounded-lg border border-[#d5dae1] bg-[#f8f9fa] px-4 text-sm text-[#344054] outline-none transition focus:border-blue-500 focus:ring-2 focus:ring-blue-500/15" /></label>
              <button className="mt-1 h-11 rounded-lg bg-[#121827] px-5 text-sm font-bold text-white transition hover:bg-slate-800">Lưu thay đổi</button>
              {saved && <span className="ml-3 text-sm font-medium text-green-700" role="status">Đã lưu thông tin</span>}
            </form>
          </section>

          <section className="rounded-[22px] border border-[#dfe3e8] bg-white p-6 shadow-sm">
            <div className="mb-6 flex items-center gap-2.5"><Icon name="shield" className="size-5 text-[#98a2b3]" /><h2 className="text-lg font-bold">Bảo mật</h2></div>
            <button className="flex w-full items-center gap-3 rounded-xl border border-[#e5e7eb] p-3 text-left transition hover:bg-slate-50">
              <span className="flex size-11 shrink-0 items-center justify-center rounded-full bg-[#f2f4f7] text-[#667085]"><Icon name="lock" className="size-4" /></span>
              <span className="min-w-0 flex-1"><strong className="block text-sm">Đổi mật khẩu</strong><span className="text-xs text-[#667085]">Cập nhật 3 tháng trước</span></span>
              <Icon name="chevron" className="size-5 text-[#98a2b3]" />
            </button>
          </section>

          <section className="rounded-[22px] border border-[#dfe3e8] bg-white p-6 shadow-sm md:col-start-1">
            <div className="mb-5 flex items-center gap-2.5"><Icon name="users" className="size-5 text-[#98a2b3]" /><h2 className="text-lg font-bold">Thành viên trong hộ</h2></div>
            <div className="space-y-1.5">
              {householdMembers.map((member) => (
                <div key={member.name} className={`flex items-center gap-3 rounded-xl px-2.5 py-2 ${member.current ? "border border-[#e5e7eb] bg-[#f8f9fa]" : ""}`}>
                  <span className={`flex size-10 shrink-0 items-center justify-center rounded-full text-sm font-bold ${member.current ? "bg-[#dbeafe] text-[#245bd7]" : "bg-[#eaecf0] text-[#475467]"}`}>{member.initials}</span>
                  <span><strong className="text-sm">{member.name} {member.current && <em className="ml-1 not-italic text-green-600">(Bạn)</em>}</strong><span className="block text-xs text-[#667085]">{member.detail}</span></span>
                </div>
              ))}
              <button className="mt-2 flex items-center gap-3 px-2.5 py-2 text-sm text-[#667085] hover:text-[#344054]"><span className="flex size-10 items-center justify-center rounded-full border-2 border-dashed border-[#cbd1da]"><Icon name="plus" /></span>Thêm thành viên</button>
            </div>
          </section>
        </div>
      </div>
    </main>
  );
}
