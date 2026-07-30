"use client";

import {
  ArrowLeft,
  ArrowRight,
  BadgeCheck,
  Bell,
  Building2,
  CalendarDays,
  Check,
  CheckCircle2,
  ChevronRight,
  CircleUserRound,
  Clock3,
  Download,
  FileImage,
  Flashlight,
  History,
  KeyRound,
  LockKeyhole,
  LogOut,
  MapPin,
  MessageCircle,
  MoreHorizontal,
  Phone,
  QrCode,
  RefreshCcw,
  ScanLine,
  Send,
  Share2,
  ShieldCheck,
  Sparkles,
  UserRound,
  UserRoundPlus,
  X,
  XCircle,
} from "lucide-react";
import {
  FormEvent,
  ReactNode,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";

type Role = "resident" | "guard";
type AuthMode = "login" | "register";
type Screen =
  | "role"
  | "auth"
  | "resident-chat"
  | "resident-qr"
  | "resident-qr-detail"
  | "guard-scan"
  | "guard-result";
type QrStatus = "active" | "used" | "expired";
type ScanMode = "valid" | "expired";
type Decision = "allow" | "reject" | null;

type Invite = {
  id: string;
  guest: string;
  phone: string;
  time: string;
  status: QrStatus;
  statusLabel: string;
  destination: string;
  purpose: string;
  vehicle: string;
  owner: string;
  ownerPhone: string;
};

const initialInvites: Invite[] = [
  {
    id: "GK-0826-1548",
    guest: "Nguyễn Minh Anh",
    phone: "090 123 4567",
    time: "Hôm nay • 16:30–18:00",
    status: "active",
    statusLabel: "Đang hiệu lực",
    destination: "Tòa A2 • Căn 1505",
    purpose: "Giao tài liệu",
    vehicle: "59A3-248.16",
    owner: "Nguyễn Anh Tuấn",
    ownerPhone: "090 888 2468",
  },
  {
    id: "GK-0729-0912",
    guest: "Trần Quang Minh",
    phone: "091 456 8890",
    time: "29/07/2026 • 09:00",
    status: "used",
    statusLabel: "Đã sử dụng",
    destination: "Tòa A2 • Căn 1505",
    purpose: "Thăm người thân",
    vehicle: "Không đăng ký",
    owner: "Nguyễn Anh Tuấn",
    ownerPhone: "090 888 2468",
  },
  {
    id: "GK-0718-1730",
    guest: "Lê Gia Hân",
    phone: "098 442 1988",
    time: "18/07/2026 • 17:30",
    status: "expired",
    statusLabel: "Đã hết hạn",
    destination: "Tòa A2 • Căn 1505",
    purpose: "Giao hàng",
    vehicle: "51H-772.09",
    owner: "Nguyễn Anh Tuấn",
    ownerPhone: "090 888 2468",
  },
];

function buildQrMatrix(token: string) {
  let hash = 2166136261;
  for (const character of token) {
    hash ^= character.charCodeAt(0);
    hash = Math.imul(hash, 16777619);
  }

  function finderCell(row: number, column: number, top: number, left: number) {
    const localRow = row - top;
    const localColumn = column - left;
    if (localRow < 0 || localRow > 6 || localColumn < 0 || localColumn > 6) {
      return null;
    }
    const outer =
      localRow === 0 || localRow === 6 || localColumn === 0 || localColumn === 6;
    const inner =
      localRow >= 2 && localRow <= 4 && localColumn >= 2 && localColumn <= 4;
    return outer || inner;
  }

  return Array.from({ length: 21 }, (_, row) =>
    Array.from({ length: 21 }, (_, column) => {
      for (const [top, left] of [
        [0, 0],
        [0, 14],
        [14, 0],
      ]) {
        const finder = finderCell(row, column, top, left);
        if (finder !== null) return finder;
      }
      const mixed =
        hash ^
        Math.imul(row + 11, 2654435761) ^
        Math.imul(column + 17, 2246822519);
      return ((mixed >>> ((row + column) % 16)) & 3) !== 0;
    }),
  );
}

function AppLogo({ compact = false }: { compact?: boolean }) {
  return (
    <div className={`brand-lockup ${compact ? "brand-lockup--compact" : ""}`}>
      <span className="brand-mark" aria-hidden="true">
        <ShieldCheck size={compact ? 19 : 22} strokeWidth={2.4} />
      </span>
      <span className="brand-copy">
        <strong>GateKeeper</strong>
        {!compact && <small>AI visitor access</small>}
      </span>
    </div>
  );
}

function IconButton({
  label,
  children,
  onClick,
  className = "",
}: {
  label: string;
  children: ReactNode;
  onClick?: () => void;
  className?: string;
}) {
  return (
    <button
      type="button"
      className={`icon-button ${className}`}
      aria-label={label}
      title={label}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

function QrMark({
  token,
  compact = false,
}: {
  token: string;
  compact?: boolean;
}) {
  const matrix = useMemo(() => buildQrMatrix(token), [token]);

  return (
    <div
      className={`qr-mark ${compact ? "qr-mark--compact" : ""}`}
      role="img"
      aria-label={`Mã QR khách truy cập ${token}`}
    >
      {matrix.flatMap((row, rowIndex) =>
        row.map((cell, columnIndex) => (
          <span
            key={`${rowIndex}-${columnIndex}`}
            className={cell ? "qr-cell qr-cell--dark" : "qr-cell"}
          />
        )),
      )}
    </div>
  );
}

function StatusBadge({
  status,
  label,
}: {
  status: QrStatus;
  label: string;
}) {
  return (
    <span className={`status-badge status-badge--${status}`}>
      <span className="status-dot" />
      {label}
    </span>
  );
}

function PhoneHeader({
  title,
  subtitle,
  onBack,
  action,
}: {
  title: string;
  subtitle?: string;
  onBack?: () => void;
  action?: ReactNode;
}) {
  return (
    <header className="phone-header">
      <div className="phone-header__left">
        {onBack ? (
          <IconButton label="Quay lại" onClick={onBack} className="icon-button--plain">
            <ArrowLeft size={20} />
          </IconButton>
        ) : (
          <span className="mini-agent-mark">
            <Sparkles size={17} />
          </span>
        )}
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
      </div>
      {action}
    </header>
  );
}

function ResidentNav({
  active,
  onNavigate,
  onAccount,
}: {
  active: "chat" | "qr";
  onNavigate: (screen: Screen) => void;
  onAccount: () => void;
}) {
  return (
    <nav className="bottom-nav" aria-label="Điều hướng cư dân">
      <button
        type="button"
        className={active === "chat" ? "bottom-nav__item is-active" : "bottom-nav__item"}
        onClick={() => onNavigate("resident-chat")}
      >
        <MessageCircle size={20} />
        <span>Trò chuyện</span>
      </button>
      <button
        type="button"
        className={active === "qr" ? "bottom-nav__item is-active" : "bottom-nav__item"}
        onClick={() => onNavigate("resident-qr")}
      >
        <QrCode size={20} />
        <span>Mã QR</span>
      </button>
      <button type="button" className="bottom-nav__item" onClick={onAccount}>
        <CircleUserRound size={20} />
        <span>Đổi vai trò</span>
      </button>
    </nav>
  );
}

export function GateKeeperApp() {
  const [role, setRole] = useState<Role | null>(null);
  const [screen, setScreen] = useState<Screen>("role");
  const [authMode, setAuthMode] = useState<AuthMode>("login");
  const [chatInput, setChatInput] = useState("");
  const [chatStage, setChatStage] = useState<"idle" | "typing" | "confirm" | "created">(
    "idle",
  );
  const [invites, setInvites] = useState<Invite[]>(initialInvites);
  const [qrFilter, setQrFilter] = useState<QrStatus>("active");
  const [selectedInvite, setSelectedInvite] = useState<Invite>(initialInvites[0]);
  const [lastUserMessage, setLastUserMessage] = useState("");
  const [toast, setToast] = useState("");
  const [scanMode, setScanMode] = useState<ScanMode>("valid");
  const [isScanning, setIsScanning] = useState(false);
  const [scannedInvite, setScannedInvite] = useState<Invite | null>(null);
  const [decisionSheet, setDecisionSheet] = useState<Decision>(null);
  const [decision, setDecision] = useState<Decision>(null);
  const [rejectReason, setRejectReason] = useState("Khách không đúng thông tin");
  const toastTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const chatTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const scanTimer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const chatScrollRef = useRef<HTMLElement | null>(null);
  const sheetRef = useRef<HTMLElement | null>(null);

  const visibleInvites = useMemo(
    () => invites.filter((invite) => invite.status === qrFilter),
    [invites, qrFilter],
  );
  const activeInviteCount = useMemo(
    () => invites.filter((invite) => invite.status === "active").length,
    [invites],
  );
  const scanInvite = useMemo(
    () =>
      scanMode === "valid"
        ? invites.find((invite) => invite.status === "active") ?? null
        : invites.find((invite) => invite.status === "expired") ??
          invites.find((invite) => invite.status === "used") ??
          null,
    [invites, scanMode],
  );

  useEffect(() => {
    if (!chatScrollRef.current) return;
    chatScrollRef.current.scrollTo({
      top: chatScrollRef.current.scrollHeight,
      behavior: "smooth",
    });
  }, [chatStage, lastUserMessage]);

  useEffect(() => {
    if (!decisionSheet) return;
    const sheet = sheetRef.current;
    const previouslyFocused = document.activeElement as HTMLElement | null;
    sheet?.querySelector<HTMLButtonElement>(".sheet-close")?.focus();

    function handleDialogKeys(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setDecisionSheet(null);
        return;
      }
      if (event.key !== "Tab" || !sheet) return;
      const focusable = Array.from(
        sheet.querySelectorAll<HTMLElement>(
          'button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])',
        ),
      );
      if (!focusable.length) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }

    document.addEventListener("keydown", handleDialogKeys);
    return () => {
      document.removeEventListener("keydown", handleDialogKeys);
      previouslyFocused?.focus();
    };
  }, [decisionSheet]);

  useEffect(
    () => () => {
      if (toastTimer.current) clearTimeout(toastTimer.current);
      if (chatTimer.current) clearTimeout(chatTimer.current);
      if (scanTimer.current) clearTimeout(scanTimer.current);
    },
    [],
  );

  function clearPendingActions() {
    if (chatTimer.current) clearTimeout(chatTimer.current);
    if (scanTimer.current) clearTimeout(scanTimer.current);
    chatTimer.current = null;
    scanTimer.current = null;
    setIsScanning(false);
  }

  function notify(message: string) {
    setToast(message);
    if (toastTimer.current) clearTimeout(toastTimer.current);
    toastTimer.current = setTimeout(() => setToast(""), 2400);
  }

  function beginRole(nextRole: Role) {
    clearPendingActions();
    setScannedInvite(null);
    setRole(nextRole);
    setAuthMode("login");
    setScreen("auth");
  }

  function enterDemo(nextRole: Role) {
    clearPendingActions();
    setScannedInvite(null);
    setRole(nextRole);
    setDecision(null);
    setDecisionSheet(null);
    setScreen(nextRole === "resident" ? "resident-chat" : "guard-scan");
  }

  function resetPrototype() {
    clearPendingActions();
    setRole(null);
    setAuthMode("login");
    setScreen("role");
    setChatInput("");
    setChatStage("idle");
    setLastUserMessage("");
    setInvites(initialInvites);
    setSelectedInvite(initialInvites[0]);
    setQrFilter("active");
    setScanMode("valid");
    setScannedInvite(null);
    setDecision(null);
    setDecisionSheet(null);
    setRejectReason("Khách không đúng thông tin");
  }

  function exitToRoleSelection() {
    clearPendingActions();
    setScannedInvite(null);
    setRole(null);
    setAuthMode("login");
    setScreen("role");
    setDecision(null);
    setDecisionSheet(null);
  }

  function handleAuth(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!role) return;
    notify(authMode === "login" ? "Đăng nhập thành công" : "Tạo tài khoản thành công");
    enterDemo(role);
  }

  function submitChat(prefill?: string) {
    const message = (prefill ?? chatInput).trim();
    if (!message || chatStage === "typing") return;
    if (message.toLowerCase().includes("xem") && message.toLowerCase().includes("qr")) {
      setScreen("resident-qr");
      setChatInput("");
      return;
    }
    setLastUserMessage(message);
    setChatInput("");
    setChatStage("typing");
    if (chatTimer.current) clearTimeout(chatTimer.current);
    chatTimer.current = setTimeout(() => {
      setChatStage("confirm");
      chatTimer.current = null;
    }, 720);
  }

  function createInvite() {
    const newInvite: Invite = {
      id: `GK-${String(Date.now()).slice(-8)}`,
      guest: "Nguyễn Minh Anh",
      phone: "090 123 4567",
      time: "01/08/2026 • 16:30–18:00",
      status: "active",
      statusLabel: "Đang hiệu lực",
      destination: "Tòa A2 • Căn 1505",
      purpose: "Giao tài liệu",
      vehicle: "59A3-248.16",
      owner: "Nguyễn Anh Tuấn",
      ownerPhone: "090 888 2468",
    };
    setInvites((current) => [newInvite, ...current]);
    setSelectedInvite(newInvite);
    setChatStage("created");
    notify("Đã tạo mã QR cho Nguyễn Minh Anh");
  }

  function startScan() {
    if (isScanning || !scanInvite) {
      if (!scanInvite) notify("Không có mã phù hợp để quét trong chế độ này");
      return;
    }
    setScannedInvite(scanInvite);
    setIsScanning(true);
    setDecision(null);
    if (scanTimer.current) clearTimeout(scanTimer.current);
    scanTimer.current = setTimeout(() => {
      setIsScanning(false);
      setScreen("guard-result");
      scanTimer.current = null;
    }, 900);
  }

  function confirmDecision() {
    if (!decisionSheet || !scannedInvite) return;
    if (decisionSheet === "allow") {
      setInvites((current) =>
        current.map((invite) =>
          invite.id === scannedInvite.id
            ? { ...invite, status: "used", statusLabel: "Đã sử dụng" }
            : invite,
        ),
      );
    }
    setDecision(decisionSheet);
    setDecisionSheet(null);
    notify(decisionSheet === "allow" ? "Đã ghi nhận cho qua" : "Đã ghi nhận từ chối");
  }

  function cancelSelectedInvite() {
    const cancelled = {
      ...selectedInvite,
      status: "expired" as const,
      statusLabel: "Đã hủy",
    };
    setSelectedInvite(cancelled);
    setInvites((current) =>
      current.map((invite) => (invite.id === cancelled.id ? cancelled : invite)),
    );
    notify("Đã hủy mã khách");
  }

  function renderPhone() {
    if (screen === "role") {
      return (
        <div className="app-screen role-screen">
          <div className="role-hero">
            <div className="role-hero__glow" />
            <AppLogo />
            <span className="eyebrow eyebrow--light">Ra vào nhẹ nhàng hơn</span>
            <h1>Chào bạn, hôm nay bạn đến với vai trò nào?</h1>
            <p>Chọn đúng vai trò để GateKeeper đưa bạn vào luồng phù hợp.</p>
          </div>
          <div className="role-picker">
            <button type="button" className="role-card" onClick={() => beginRole("resident")}>
              <span className="role-card__icon role-card__icon--resident">
                <Building2 size={24} />
              </span>
              <span className="role-card__copy">
                <strong>Tôi là Cư dân</strong>
                <small>Đăng ký khách và tạo mã QR trong cuộc trò chuyện</small>
              </span>
              <ChevronRight size={20} className="role-card__arrow" />
            </button>
            <button type="button" className="role-card" onClick={() => beginRole("guard")}>
              <span className="role-card__icon role-card__icon--guard">
                <ShieldCheck size={24} />
              </span>
              <span className="role-card__copy">
                <strong>Tôi là Bảo an</strong>
                <small>Quét mã và quyết định cho khách qua cổng</small>
              </span>
              <ChevronRight size={20} className="role-card__arrow" />
            </button>
            <div className="trust-note">
              <LockKeyhole size={16} />
              <span>Dữ liệu trong prototype là dữ liệu giả lập.</span>
            </div>
          </div>
        </div>
      );
    }

    if (screen === "auth" && role) {
      const isResident = role === "resident";
      return (
        <div className="app-screen auth-screen">
          <div className="auth-top">
            <IconButton
              label="Quay lại chọn vai trò"
              onClick={() => setScreen("role")}
              className="icon-button--plain"
            >
              <ArrowLeft size={21} />
            </IconButton>
            <AppLogo compact />
            <span className={`role-chip role-chip--${role}`}>
              {isResident ? "Cư dân" : "Bảo an"}
            </span>
          </div>
          <div className="auth-content">
            <span className={`auth-illustration auth-illustration--${role}`}>
              {isResident ? <Building2 size={30} /> : <ShieldCheck size={30} />}
            </span>
            <h1>{authMode === "login" ? "Chào mừng trở lại" : "Tạo tài khoản mới"}</h1>
            <p>
              {isResident
                ? "Quản lý khách ghé thăm căn hộ thật nhanh."
                : "Xác thực lượt vào rõ ràng, an toàn tại cổng."}
            </p>
            <div className="auth-tabs" role="tablist" aria-label="Chọn hình thức xác thực">
              <button
                type="button"
                role="tab"
                aria-selected={authMode === "login"}
                className={authMode === "login" ? "is-active" : ""}
                onClick={() => setAuthMode("login")}
              >
                Đăng nhập
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={authMode === "register"}
                className={authMode === "register" ? "is-active" : ""}
                onClick={() => setAuthMode("register")}
              >
                Đăng ký
              </button>
            </div>
            <form className="auth-form" onSubmit={handleAuth}>
              {authMode === "register" && (
                <label className="field">
                  <span>Họ và tên</span>
                  <span className="field__control">
                    <UserRound size={18} />
                    <input
                      name="fullName"
                      defaultValue={isResident ? "Nguyễn Anh Tuấn" : "Nguyễn Văn Nam"}
                      autoComplete="name"
                      required
                    />
                  </span>
                </label>
              )}
              <label className="field">
                <span>{isResident ? "Số điện thoại" : "Mã nhân viên"}</span>
                <span className="field__control">
                  {isResident ? <Phone size={18} /> : <BadgeCheck size={18} />}
                  <input
                    name="account"
                    defaultValue={isResident ? "090 888 2468" : "BA-2048"}
                    inputMode={isResident ? "tel" : "text"}
                    autoComplete="username"
                    required
                  />
                </span>
              </label>
              {authMode === "register" && (
                <label className="field">
                  <span>{isResident ? "Tòa / Căn hộ" : "Chốt phụ trách"}</span>
                  <span className="field__control">
                    <MapPin size={18} />
                    <input
                      name="location"
                      defaultValue={isResident ? "A2-1505" : "Cổng A"}
                      required
                    />
                  </span>
                </label>
              )}
              <label className="field">
                <span>Mật khẩu</span>
                <span className="field__control">
                  <KeyRound size={18} />
                  <input
                    name="password"
                    type="password"
                    defaultValue="12345678"
                    autoComplete={authMode === "login" ? "current-password" : "new-password"}
                    minLength={6}
                    required
                  />
                </span>
              </label>
              {authMode === "login" && (
                <div className="auth-options">
                  <label>
                    <input type="checkbox" defaultChecked /> Ghi nhớ tôi
                  </label>
                  <button type="button" onClick={() => notify("Đã gửi hướng dẫn đặt lại mật khẩu")}>
                    Quên mật khẩu?
                  </button>
                </div>
              )}
              <button className="primary-button primary-button--full" type="submit">
                {authMode === "login"
                  ? "Đăng nhập"
                  : isResident
                    ? "Tạo tài khoản cư dân"
                    : "Tạo tài khoản bảo an"}
                <ArrowRight size={18} />
              </button>
            </form>
            <button
              type="button"
              className="switch-role"
              onClick={() => beginRole(isResident ? "guard" : "resident")}
            >
              Không phải {isResident ? "cư dân" : "bảo an"}?{" "}
              <strong>Đổi vai trò</strong>
            </button>
          </div>
        </div>
      );
    }

    if (screen === "resident-chat") {
      return (
        <div className="app-screen resident-screen">
          <PhoneHeader
            title="GateKeeper AI"
            subtitle="Trợ lý đăng ký khách"
            action={
              <div className="header-action-group">
                <IconButton label="Thông báo" onClick={() => notify("Bạn chưa có thông báo mới")}>
                  <Bell size={19} />
                </IconButton>
                <IconButton label="Đăng xuất" onClick={exitToRoleSelection}>
                  <LogOut size={18} />
                </IconButton>
              </div>
            }
          />
          <main className="chat-scroll" aria-live="polite" ref={chatScrollRef}>
            <div className="day-divider"><span>Hôm nay</span></div>
            <div className="message-row message-row--agent">
              <span className="message-avatar"><Sparkles size={15} /></span>
              <div>
                <div className="bubble bubble--agent">
                  Xin chào, Anh Tuấn! Tôi có thể giúp bạn đăng ký khách và tạo mã QR.
                  Hãy cho tôi biết tên khách và thời gian dự kiến đến.
                </div>
                <time>09:41</time>
              </div>
            </div>
            {lastUserMessage && chatStage !== "idle" && (
              <div className="message-row message-row--user">
                <div>
                  <div className="bubble bubble--user">{lastUserMessage}</div>
                  <time>09:42</time>
                </div>
              </div>
            )}
            {chatStage === "typing" && (
              <div className="message-row message-row--agent">
                <span className="message-avatar"><Sparkles size={15} /></span>
                <div className="typing-bubble" aria-label="GateKeeper AI đang nhập">
                  <span />
                  <span />
                  <span />
                </div>
              </div>
            )}
            {(chatStage === "confirm" || chatStage === "created") && (
              <div className="message-row message-row--agent">
                <span className="message-avatar"><Sparkles size={15} /></span>
                <div>
                  <div className="bubble bubble--agent">
                    Tôi đã điền thông tin từ yêu cầu của bạn. Vui lòng kiểm tra trước
                    khi tạo mã.
                  </div>
                  <time>09:42</time>
                </div>
              </div>
            )}
            {chatStage === "confirm" && (
              <section className="chat-card confirmation-card">
                <div className="card-heading">
                  <span className="card-heading__icon"><UserRoundPlus size={20} /></span>
                  <div>
                    <p>Xác nhận thông tin khách</p>
                    <small>Mã chỉ được tạo sau khi bạn xác nhận</small>
                  </div>
                </div>
                <dl className="data-list">
                  <div><dt>Khách</dt><dd>Nguyễn Minh Anh</dd></div>
                  <div><dt>Số điện thoại</dt><dd>090 123 4567</dd></div>
                  <div><dt>Thời gian</dt><dd>16:30 • 01/08/2026</dd></div>
                  <div><dt>Hiệu lực</dt><dd>90 phút</dd></div>
                  <div><dt>Mục đích</dt><dd>Giao tài liệu</dd></div>
                </dl>
                <div className="card-actions">
                  <button
                    type="button"
                    className="secondary-button"
                    onClick={() => {
                      setChatInput(lastUserMessage);
                      setChatStage("idle");
                    }}
                  >
                    Chỉnh sửa
                  </button>
                  <button type="button" className="primary-button" onClick={createInvite}>
                    <QrCode size={17} /> Xác nhận tạo QR
                  </button>
                </div>
              </section>
            )}
            {chatStage === "created" && (
              <>
                <div className="message-row message-row--agent">
                  <span className="message-avatar"><Check size={15} /></span>
                  <div>
                    <div className="bubble bubble--agent">
                      Đã tạo mã thành công. Bạn có thể gửi mã này cho khách.
                    </div>
                    <time>09:43</time>
                  </div>
                </div>
                <section className="chat-card qr-created-card">
                  <div className="qr-created-card__top">
                    <StatusBadge status="active" label="Đang hiệu lực" />
                    <button
                      type="button"
                      aria-label="Tùy chọn mã QR"
                      onClick={() => notify("Đã mở thêm tùy chọn")}
                    >
                      <MoreHorizontal size={19} />
                    </button>
                  </div>
                  <div className="qr-created-card__qr">
                    <QrMark token={selectedInvite.id} />
                  </div>
                  <h3>{selectedInvite.guest}</h3>
                  <p>{selectedInvite.time}</p>
                  <div className="qr-created-card__buttons">
                    <button type="button" onClick={() => notify("Đã lưu mã QR vào thiết bị")}>
                      <Download size={17} /> Tải mã
                    </button>
                    <button type="button" onClick={() => notify("Đã sao chép liên kết chia sẻ")}>
                      <Share2 size={17} /> Chia sẻ
                    </button>
                  </div>
                  <button
                    type="button"
                    className="text-button"
                    onClick={() => setScreen("resident-qr-detail")}
                  >
                    Xem chi tiết <ChevronRight size={15} />
                  </button>
                </section>
              </>
            )}
            {chatStage === "idle" && (
              <div className="quick-prompts">
                <button
                  type="button"
                  onClick={() =>
                    submitChat("Đăng ký chị Minh Anh đến giao tài liệu lúc 16:30 ngày 01/08/2026")
                  }
                >
                  <UserRoundPlus size={17} /> Đăng ký khách mới
                </button>
                <button type="button" onClick={() => submitChat("Xem mã QR hôm nay")}>
                  <QrCode size={17} /> Xem mã QR hôm nay
                </button>
                <button
                  type="button"
                  onClick={() => submitChat("Đăng ký khách đến vào ngày mai")}
                >
                  <CalendarDays size={17} /> Khách đến ngày mai
                </button>
              </div>
            )}
          </main>
          <div className="composer">
            <div className="composer__field">
              <input
                value={chatInput}
                onChange={(event) => setChatInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter") submitChat();
                }}
                aria-label="Nhập yêu cầu đăng ký khách"
                placeholder="Nhập yêu cầu đăng ký khách…"
                disabled={chatStage === "typing"}
              />
              <button
                type="button"
                aria-label="Gửi tin nhắn"
                disabled={!chatInput.trim() || chatStage === "typing"}
                onClick={() => submitChat()}
              >
                <Send size={18} />
              </button>
            </div>
            <p>AI sẽ luôn yêu cầu bạn xác nhận trước khi tạo mã.</p>
          </div>
          <ResidentNav active="chat" onNavigate={setScreen} onAccount={exitToRoleSelection} />
        </div>
      );
    }

    if (screen === "resident-qr") {
      return (
        <div className="app-screen resident-screen">
          <PhoneHeader
            title="Mã QR của tôi"
            subtitle={`${invites.length} lượt khách đã tạo`}
            action={
              <button
                type="button"
                className="header-create-button"
                onClick={() => {
                  setChatStage("idle");
                  setScreen("resident-chat");
                }}
              >
                <UserRoundPlus size={17} /> Tạo mới
              </button>
            }
          />
          <main className="qr-list-screen">
            <section className="upcoming-summary">
              <div>
                <span className="eyebrow">Sắp tới</span>
                <h2>{activeInviteCount} khách đang chờ</h2>
                <p>
                  {activeInviteCount
                    ? "Mã gần nhất có hiệu lực lúc 16:30 hôm nay."
                    : "Chưa có khách nào đang chờ tại cổng."}
                </p>
              </div>
              <span className="summary-icon"><CalendarDays size={24} /></span>
            </section>
            <div className="filter-tabs" role="tablist" aria-label="Lọc mã QR">
              {(
                [
                  ["active", "Sắp tới"],
                  ["used", "Đã dùng"],
                  ["expired", "Hết hạn"],
                ] as [QrStatus, string][]
              ).map(([value, label]) => (
                <button
                  type="button"
                  role="tab"
                  aria-selected={qrFilter === value}
                  className={qrFilter === value ? "is-active" : ""}
                  onClick={() => setQrFilter(value)}
                  key={value}
                >
                  {label}
                </button>
              ))}
            </div>
            <div className="invite-list">
              {visibleInvites.length ? (
                visibleInvites.map((invite) => (
                  <button
                    type="button"
                    className="invite-card"
                    key={invite.id}
                    onClick={() => {
                      setSelectedInvite(invite);
                      setScreen("resident-qr-detail");
                    }}
                  >
                    <span className="invite-card__qr">
                      <QrMark token={invite.id} compact />
                    </span>
                    <span className="invite-card__copy">
                      <StatusBadge status={invite.status} label={invite.statusLabel} />
                      <strong>{invite.guest}</strong>
                      <small><Clock3 size={14} /> {invite.time}</small>
                      <small className="invite-id">{invite.id}</small>
                    </span>
                    <ChevronRight size={19} className="invite-card__arrow" />
                  </button>
                ))
              ) : (
                <div className="empty-state">
                  <span><QrCode size={28} /></span>
                  <h3>Chưa có mã trong mục này</h3>
                  <p>Hãy nhắn GateKeeper AI để đăng ký khách mới.</p>
                  <button type="button" className="primary-button" onClick={() => setScreen("resident-chat")}>
                    Tạo mã ngay
                  </button>
                </div>
              )}
            </div>
          </main>
          <ResidentNav active="qr" onNavigate={setScreen} onAccount={exitToRoleSelection} />
        </div>
      );
    }

    if (screen === "resident-qr-detail") {
      return (
        <div className="app-screen resident-screen">
          <PhoneHeader
            title="Chi tiết mã khách"
            onBack={() => setScreen("resident-qr")}
            action={
              <IconButton label="Chia sẻ" onClick={() => notify("Đã sao chép liên kết chia sẻ")}>
                <Share2 size={19} />
              </IconButton>
            }
          />
          <main className="qr-detail-screen">
            <section className="qr-ticket">
              <div className="qr-ticket__status">
                <StatusBadge status={selectedInvite.status} label={selectedInvite.statusLabel} />
                <span>{selectedInvite.id}</span>
              </div>
              <div className="qr-ticket__mark">
                <QrMark token={selectedInvite.id} />
              </div>
              <h2>{selectedInvite.guest}</h2>
              <p>Đưa mã này cho bảo an khi đến cổng</p>
              <div className="ticket-dashes"><span /><span /></div>
              <dl className="ticket-data">
                <div><dt>Thời gian</dt><dd>{selectedInvite.time}</dd></div>
                <div><dt>Số điện thoại</dt><dd>{selectedInvite.phone}</dd></div>
                <div><dt>Điểm đến</dt><dd>{selectedInvite.destination}</dd></div>
                <div><dt>Mục đích</dt><dd>{selectedInvite.purpose}</dd></div>
              </dl>
            </section>
            <div className="detail-actions">
              <button type="button" className="primary-button" onClick={() => notify("Đã lưu mã QR vào thiết bị")}>
                <Download size={18} /> Tải mã QR
              </button>
              <button type="button" className="secondary-button" onClick={() => notify("Đã sao chép liên kết chia sẻ")}>
                <Share2 size={18} /> Chia sẻ
              </button>
            </div>
            {selectedInvite.status === "active" && (
              <button type="button" className="danger-text-button" onClick={cancelSelectedInvite}>
                Hủy mã khách
              </button>
            )}
          </main>
        </div>
      );
    }

    if (screen === "guard-scan") {
      return (
        <div className="app-screen guard-screen">
          <PhoneHeader
            title="Quét mã khách"
            subtitle="Cổng A • Nguyễn Văn Nam"
            action={
              <div className="header-action-group">
                <IconButton label="Lịch sử quét" onClick={() => notify("Ca trực hôm nay: 18 lượt quét")}>
                  <History size={19} />
                </IconButton>
                <IconButton label="Đăng xuất" onClick={exitToRoleSelection}>
                  <LogOut size={18} />
                </IconButton>
              </div>
            }
          />
          <main className="scanner-screen">
            <div className="scanner-mode">
              <span>Chế độ demo</span>
              <div>
                <button
                  type="button"
                  className={scanMode === "valid" ? "is-active" : ""}
                  onClick={() => setScanMode("valid")}
                  disabled={isScanning}
                >
                  Mã hợp lệ
                </button>
                <button
                  type="button"
                  className={scanMode === "expired" ? "is-active" : ""}
                  onClick={() => setScanMode("expired")}
                  disabled={isScanning}
                >
                  Mã hết hạn
                </button>
              </div>
            </div>
            <section className="camera-view">
              <div className="camera-noise" />
              <div className="camera-status"><span /> Camera sẵn sàng</div>
              <div className={`scan-frame ${isScanning ? "is-scanning" : ""}`}>
                <span className="corner corner--tl" />
                <span className="corner corner--tr" />
                <span className="corner corner--bl" />
                <span className="corner corner--br" />
                <div className="scan-line" />
                <QrMark token={scanInvite?.id ?? "GK-NO-ACTIVE"} compact />
              </div>
              <div className="camera-copy">
                <strong>
                  {isScanning
                    ? "Đang xác thực mã…"
                    : scanInvite
                      ? "Đưa mã QR vào giữa khung"
                      : "Không có mã phù hợp"}
                </strong>
                <span>
                  {isScanning
                    ? "Vui lòng giữ điện thoại ổn định"
                    : scanInvite
                      ? "Hệ thống sẽ tự động nhận diện"
                      : "Hãy đổi chế độ hoặc tạo một mã khách mới"}
                </span>
              </div>
              <div className="camera-tools">
                <button type="button" onClick={() => notify("Đã bật đèn flash")}>
                  <Flashlight size={20} /><span>Đèn</span>
                </button>
                <button type="button" onClick={() => notify("Đã mở thư viện ảnh")}>
                  <FileImage size={20} /><span>Thư viện</span>
                </button>
                <button
                  type="button"
                  onClick={() =>
                    notify(
                      scanInvite
                        ? `Nhập mã: ${scanInvite.id}`
                        : "Không có mã phù hợp trong chế độ này",
                    )
                  }
                >
                  <KeyRound size={20} /><span>Nhập mã</span>
                </button>
              </div>
            </section>
            <div className="scanner-actions">
              <button
                type="button"
                className="scan-button"
                onClick={startScan}
                disabled={isScanning || !scanInvite}
              >
                {isScanning ? <RefreshCcw size={19} className="spin" /> : <ScanLine size={20} />}
                {isScanning
                  ? "Đang xác thực…"
                  : scanInvite
                    ? "Mô phỏng quét mã"
                    : "Không có mã phù hợp"}
              </button>
              <p><ShieldCheck size={15} /> AI chỉ xác thực mã; bảo an đưa ra quyết định cuối cùng.</p>
            </div>
          </main>
        </div>
      );
    }

    if (screen === "guard-result") {
      if (!scannedInvite) {
        return (
          <div className="app-screen guard-screen">
            <PhoneHeader
              title="Không có lượt quét"
              subtitle="Dữ liệu quét chưa sẵn sàng"
              onBack={() => setScreen("guard-scan")}
            />
            <main className="empty-state result-empty-state">
              <span><QrCode size={28} /></span>
              <h3>Chưa có mã nào được quét</h3>
              <p>Quay lại màn quét và chọn một mã phù hợp để tiếp tục.</p>
              <button type="button" className="primary-button" onClick={() => setScreen("guard-scan")}>
                Quay lại quét mã
              </button>
            </main>
          </div>
        );
      }
      const currentScanInvite = scannedInvite;
      const isValid = scanMode === "valid";
      if (decision) {
        const allowed = decision === "allow";
        return (
          <div className="app-screen guard-screen">
            <PhoneHeader
              title="Kết quả xử lý"
              subtitle="Cổng A • Ca sáng"
              action={<span className="secure-pill"><LockKeyhole size={14} /> Đã lưu</span>}
            />
            <main className="decision-complete">
              <span className={`decision-icon ${allowed ? "decision-icon--allow" : "decision-icon--reject"}`}>
                {allowed ? <CheckCircle2 size={42} /> : <XCircle size={42} />}
              </span>
              <span className="eyebrow">{allowed ? "Hoàn tất lượt vào" : "Đã ghi nhận"}</span>
              <h1>{allowed ? "Đã cho khách qua" : "Đã từ chối lượt vào"}</h1>
              <p>
                {allowed
                  ? "Mã đã được đánh dấu là đã sử dụng và không thể quét lại."
                  : `Lý do: ${rejectReason}. Mã vẫn được giữ để đối soát.`}
              </p>
              <section className="decision-receipt">
                <div className="receipt-person">
                  <span>{currentScanInvite.guest.split(" ").slice(-2).map((part) => part[0]).join("")}</span>
                  <div><strong>{currentScanInvite.guest}</strong><small>{currentScanInvite.phone}</small></div>
                </div>
                <dl>
                  <div><dt>Quyết định</dt><dd>{allowed ? "Cho qua" : "Từ chối"}</dd></div>
                  <div><dt>Thời gian</dt><dd>09:42 • 01/08/2026</dd></div>
                  <div><dt>Thực hiện</dt><dd>Nguyễn Văn Nam</dd></div>
                  <div><dt>Vị trí</dt><dd>Cổng A</dd></div>
                </dl>
              </section>
              <button
                type="button"
                className="primary-button primary-button--full"
                onClick={() => {
                  setDecision(null);
                  setScannedInvite(null);
                  setScreen("guard-scan");
                }}
              >
                <ScanLine size={19} /> Quét khách tiếp theo
              </button>
              <button type="button" className="text-button" onClick={() => notify("Đã mở nhật ký ca trực")}>
                Xem nhật ký ca trực <ChevronRight size={15} />
              </button>
            </main>
          </div>
        );
      }

      return (
        <div className="app-screen guard-screen">
          <PhoneHeader
            title="Kết quả xác thực"
            subtitle={`Mã #${currentScanInvite.id}`}
            onBack={() => setScreen("guard-scan")}
            action={
              <span className={`secure-pill ${!isValid ? "secure-pill--danger" : ""}`}>
                {isValid ? <ShieldCheck size={14} /> : <XCircle size={14} />}
                {isValid ? "Đã xác thực" : "Bị chặn"}
              </span>
            }
          />
          <main className="result-scroll">
            <section className={`validation-banner ${isValid ? "validation-banner--valid" : "validation-banner--invalid"}`}>
              <span>{isValid ? <CheckCircle2 size={27} /> : <XCircle size={27} />}</span>
              <div>
                <h2>{isValid ? "Mã hợp lệ" : "Mã đã hết hạn"}</h2>
                <p>
                  {isValid
                    ? "Còn hiệu lực đến 18:00, 01/08/2026"
                    : "Mã hết hiệu lực lúc 18:00, 31/07/2026"}
                </p>
              </div>
            </section>
            {!isValid && (
              <div className="risk-note">
                <LockKeyhole size={17} />
                <span>Không thể cho qua bằng mã này. Hãy liên hệ cư dân để xác nhận.</span>
              </div>
            )}
            <section className="info-section">
              <div className="section-heading">
                <div><span><UserRound size={18} /></span><h3>Thông tin khách</h3></div>
                {isValid && <span className="verified-label"><BadgeCheck size={15} /> Khớp dữ liệu</span>}
              </div>
              <div className="guest-profile">
                <span className="guest-avatar">
                  {currentScanInvite.guest.split(" ").slice(-2).map((part) => part[0]).join("")}
                </span>
                <div><strong>{currentScanInvite.guest}</strong><small>Khách • {currentScanInvite.purpose}</small></div>
              </div>
              <dl className="info-grid">
                <div><dt>Số điện thoại</dt><dd>{currentScanInvite.phone}</dd></div>
                <div><dt>Biển số xe</dt><dd>{currentScanInvite.vehicle}</dd></div>
                <div><dt>Thời gian dự kiến</dt><dd>{currentScanInvite.time}</dd></div>
                <div><dt>Điểm đến</dt><dd>{currentScanInvite.destination}</dd></div>
              </dl>
            </section>
            <section className="info-section creator-section">
              <div className="section-heading">
                <div><span><Building2 size={18} /></span><h3>Người tạo mã</h3></div>
              </div>
              <div className="creator-row">
                <div className="creator-profile">
                  <span>AT</span>
                  <div><strong>{currentScanInvite.owner}</strong><small>Cư dân • A2-1505</small></div>
                </div>
                <button type="button" onClick={() => notify(`Đang gọi ${currentScanInvite.ownerPhone}`)}>
                  <Phone size={17} /> Gọi
                </button>
              </div>
              <div className="resident-phone"><Phone size={15} /> {currentScanInvite.ownerPhone}</div>
            </section>
            <div className="audit-note">
              <History size={16} />
              <span>Quyết định sẽ lưu cùng tên bảo an, cổng và thời gian xử lý.</span>
            </div>
          </main>
          <div className="decision-bar">
            {isValid ? (
              <>
                <button type="button" className="reject-button" onClick={() => setDecisionSheet("reject")}>
                  <X size={18} /> Từ chối
                </button>
                <button type="button" className="allow-button" onClick={() => setDecisionSheet("allow")}>
                  <Check size={19} /> Cho qua
                </button>
              </>
            ) : (
              <>
                <button type="button" className="secondary-button" onClick={() => setScreen("guard-scan")}>
                  <RefreshCcw size={17} /> Quét lại
                </button>
                <button type="button" className="reject-button reject-button--solid" onClick={() => setDecisionSheet("reject")}>
                  <X size={18} /> Ghi nhận từ chối
                </button>
              </>
            )}
          </div>
          {decisionSheet && (
            <div className="sheet-backdrop" role="presentation" onMouseDown={() => setDecisionSheet(null)}>
              <section
                className="decision-sheet"
                ref={sheetRef}
                role="dialog"
                aria-modal="true"
                aria-labelledby="decision-title"
                onMouseDown={(event) => event.stopPropagation()}
              >
                <div className="sheet-handle" />
                <button type="button" className="sheet-close" onClick={() => setDecisionSheet(null)} aria-label="Đóng">
                  <X size={20} />
                </button>
                <span className={`sheet-icon ${decisionSheet === "allow" ? "sheet-icon--allow" : "sheet-icon--reject"}`}>
                  {decisionSheet === "allow" ? <Check size={24} /> : <X size={24} />}
                </span>
                <h2 id="decision-title">
                  {decisionSheet === "allow" ? "Xác nhận cho khách qua?" : "Lý do từ chối lượt vào"}
                </h2>
                <p>
                  {decisionSheet === "allow"
                    ? `${currentScanInvite.guest} sẽ được ghi nhận vào Cổng A lúc 09:42.`
                    : "Chọn một lý do để lưu vào nhật ký ca trực."}
                </p>
                {decisionSheet === "reject" && (
                  <div className="reason-list">
                    {[
                      "Khách không đúng thông tin",
                      "Cư dân chưa xác nhận",
                      "Mã không khớp",
                      "Lý do khác",
                    ].map((reason) => (
                      <label key={reason} className={rejectReason === reason ? "is-selected" : ""}>
                        <input
                          type="radio"
                          name="reason"
                          value={reason}
                          checked={rejectReason === reason}
                          onChange={() => setRejectReason(reason)}
                        />
                        <span>{reason}</span>
                        <Check size={17} />
                      </label>
                    ))}
                  </div>
                )}
                <div className="sheet-actions">
                  <button type="button" className="secondary-button" onClick={() => setDecisionSheet(null)}>
                    Quay lại
                  </button>
                  <button
                    type="button"
                    className={decisionSheet === "allow" ? "allow-button" : "reject-button reject-button--solid"}
                    onClick={confirmDecision}
                  >
                    {decisionSheet === "allow" ? "Xác nhận cho qua" : "Xác nhận từ chối"}
                  </button>
                </div>
              </section>
            </div>
          )}
        </div>
      );
    }

    return null;
  }

  return (
    <div className="product-stage">
      <div className="ambient ambient--one" />
      <div className="ambient ambient--two" />
      <section className="showcase">
        <AppLogo />
        <div className="showcase-copy">
          <span className="eyebrow eyebrow--light">
            <Sparkles size={14} /> Smart visitor access
          </span>
          <h1>Đón khách đúng hẹn.<br />An tâm ngay từ cổng.</h1>
          <p>
            Một luồng liền mạch từ lời nhắn của cư dân đến quyết định rõ ràng của bảo an.
          </p>
        </div>
        <div className="flow-panel">
          <div className="flow-panel__top">
            <span>Chọn luồng để trải nghiệm</span>
            <button type="button" onClick={resetPrototype}><RefreshCcw size={15} /> Làm lại</button>
          </div>
          <button
            type="button"
            className={`flow-option ${role === "resident" ? "is-active" : ""}`}
            onClick={() => beginRole("resident")}
          >
            <span className="flow-option__number">01</span>
            <span className="flow-option__icon"><Building2 size={21} /></span>
            <span><strong>Cư dân</strong><small>Đăng nhập → Chat AI → Nhận mã QR</small></span>
            <ArrowRight size={18} />
          </button>
          <button
            type="button"
            className={`flow-option ${role === "guard" ? "is-active" : ""}`}
            onClick={() => beginRole("guard")}
          >
            <span className="flow-option__number">02</span>
            <span className="flow-option__icon"><ShieldCheck size={21} /></span>
            <span><strong>Bảo an</strong><small>Đăng nhập → Quét QR → Ra quyết định</small></span>
            <ArrowRight size={18} />
          </button>
          <div className="demo-shortcuts">
            <span>Đi thẳng tới màn hình chính:</span>
            <button type="button" onClick={() => enterDemo("resident")}>Chat cư dân</button>
            <button type="button" onClick={() => enterDemo("guard")}>Quét QR</button>
          </div>
        </div>
        <div className="showcase-footnote">
          <span><Check size={14} /></span>
          <p>
            AI hỗ trợ thu thập và xác thực dữ liệu. Quyết định cho khách qua luôn thuộc về bảo an.
          </p>
        </div>
      </section>
      <section className="device-wrap" aria-label="Prototype GateKeeper AI">
        <div className="device-speaker" />
        <div className="phone-shell">{renderPhone()}</div>
      </section>
      {toast && (
        <div className="toast" role="status">
          <CheckCircle2 size={18} />
          <span>{toast}</span>
        </div>
      )}
    </div>
  );
}
