"use strict";

const menu = document.querySelector("[data-menu]");
const sidebar = document.getElementById("sidebar");
if (menu && sidebar) {
  menu.addEventListener("click", () => {
    const open = sidebar.classList.toggle("is-open");
    menu.setAttribute("aria-expanded", String(open));
  });
}

const passwordControl = document.querySelector("[data-password]");
const password = document.getElementById("password");
if (passwordControl && password) {
  passwordControl.addEventListener("click", () => {
    const reveal = password.type === "password";
    password.type = reveal ? "text" : "password";
    passwordControl.setAttribute("aria-pressed", String(reveal));
    passwordControl.setAttribute("aria-label", reveal ? "Ẩn mật khẩu" : "Hiện mật khẩu");
  });
}

document.addEventListener("click", (event) => {
  const confirmation = event.target.closest("[data-confirm]");
  if (confirmation && !window.confirm(confirmation.dataset.confirm)) {
    event.preventDefault();
  }
  if (event.target.closest("[data-dismiss]")) {
    event.target.closest(".notice")?.remove();
  }
});

const booking = document.querySelector("form.booking-columns");
const quote = booking?.querySelector("[data-rental-quote]");
if (booking) {
  booking.addEventListener("input", (event) => {
    const name = event.target.name;
    if (["CCCD", "hoTen", "soDienThoai", "GPLX", "hanGPLX", "nhan", "tra"].includes(name)) {
      const validProfile = booking.querySelector("[data-profile-valid]");
      if (validProfile) validProfile.hidden = true;
    }
    if (quote && ["loai", "nhan", "tra"].includes(name)) {
      quote.querySelector("[data-stale-quote]").hidden = false;
      quote.querySelector("[value=save]").disabled = true;
    }
  });
}


if (quote) {
  quote.addEventListener("change", (event) => {
    const selected = event.target.closest("input[name=xe]");
    if (!selected) return;
    quote.querySelector("[data-quote-rate]").textContent = selected.dataset.rate;
    quote.querySelector("[data-quote-total]").textContent = selected.dataset.quote;
  });
}

const feeDialog = document.querySelector("#fee-dialog");
const feeRows = document.querySelector("#fee-rows");
const feeTemplate = document.querySelector("#fee-template");

function feeCents(text) {
  if (!/^[0-9]{1,16}(?:[.,][0-9]{1,2})?$/.test(text)) return 0n;
  const [whole, fractional = ""] = text.replace(",", ".").split(".");
  return BigInt(whole) * 100n + BigInt(fractional.padEnd(2, "0"));
}

function feeMoney(cents) {
  const dong = (cents / 100n).toLocaleString("vi-VN");
  const fractional = String(cents % 100n).padStart(2, "0").replace(/0+$/, "");
  return dong + (fractional ? "," + fractional : "") + " ₫";
}

if (feeDialog && feeRows && feeTemplate) {
  const feeForm = feeDialog.querySelector("form");
  const blank = document.querySelector("#fee-blank");
  const feeTable = document.querySelector("#fee-table");
  const feeTotals = document.querySelector("#fee-totals");
  const names = ["mo_ta", "can_cu", "muc_phi", "anh", "xac_nhan"];
  let editing = null;

  function refreshFees() {
    let confirmed = 0n;
    let pending = 0n;
    for (const row of feeRows.rows) {
      const amount = feeCents(row.querySelector("[name=muc_phi]").value);
      row.querySelector('[data-fee-label="muc_phi"]').textContent = feeMoney(amount);
      if (row.querySelector("[name=xac_nhan]").value === "yes") {
        confirmed += amount;
      } else {
        pending += amount;
      }
    }
    const empty = feeRows.rows.length === 0;
    blank.hidden = !empty;
    feeTable.hidden = empty;
    feeTotals.hidden = empty;
    feeTotals.querySelector("[data-fee-confirmed]").textContent = feeMoney(confirmed);
    feeTotals.querySelector("[data-fee-pending]").textContent = feeMoney(pending);
  }

  function openFee(row, preset) {
    editing = row;
    feeForm.reset();
    if (preset) {
      if (preset.moTa) feeForm.elements.namedItem("mo_ta").value = preset.moTa;
      if (preset.canCu) feeForm.elements.namedItem("can_cu").value = preset.canCu;
    }
    if (row) {
      for (const name of names) {
        feeForm.elements.namedItem(name).value = row.querySelector(`[name=${name}]`).value;
      }
    }
    feeDialog.querySelector("h2").textContent = row ? "Sửa khoản phát sinh" : "Thêm khoản phát sinh";
    feeDialog.querySelector("[data-save-fee]").textContent = row ? "Lưu thay đổi" : "Thêm khoản";
    feeDialog.showModal();
  }

  document.querySelectorAll("[data-add-fee]").forEach((button) => {
    button.addEventListener("click", () => openFee(null, button.dataset));
  });
  feeDialog.querySelectorAll("[data-close-fee]").forEach((button) => {
    button.addEventListener("click", () => feeDialog.close());
  });
  feeRows.addEventListener("click", (event) => {
    const row = event.target.closest("[data-fee]");
    if (event.target.closest("[data-edit-fee]")) openFee(row);
    if (event.target.closest("[data-remove-fee]")) {
      row.remove();
      refreshFees();
    }
  });

  feeForm.addEventListener("submit", (event) => {
    event.preventDefault();
    const values = new FormData(feeForm);
    const confirmed = values.get("xac_nhan") === "yes";
    const amount = feeForm.elements.namedItem("muc_phi");
    if (confirmed && feeCents(amount.value) === 0n) {
      amount.setCustomValidity("Nhập số tiền lớn hơn 0 cho khoản đã xác nhận.");
      amount.reportValidity();
      amount.setCustomValidity("");
      return;
    }
    const row = editing || feeTemplate.content.firstElementChild.cloneNode(true);
    for (const name of names) {
      const value = values.get(name).trim();
      row.querySelector(`[name=${name}]`).value = value;
      const label = row.querySelector(`[data-fee-label=${name}]`);
      if (label) label.textContent = value;
    }
    const status = row.querySelector('[data-fee-label="xac_nhan"]');
    status.textContent = confirmed ? "Đã xác nhận" : "Chờ xác nhận";
    status.parentElement.classList.toggle("green", confirmed);
    status.parentElement.classList.toggle("amber", !confirmed);
    if (!editing) feeRows.append(row);
    refreshFees();
    feeDialog.close();
  });

  refreshFees();
}

// Bộ lọc tự áp dụng: chọn loại xe hoặc tình trạng là lọc ngay; gõ ô tìm xe thì lọc sau khi ngừng gõ.
const autoFilter = document.querySelector("form[data-auto-filter]");
if (autoFilter) {
  const search = autoFilter.querySelector("input[name=q]");
  let timer;
  const apply = () => {
    if (search) sessionStorage.setItem("fleet-search-focus", document.activeElement === search ? "1" : "");
    autoFilter.requestSubmit();
  };
  autoFilter.addEventListener("change", (event) => {
    if (event.target.matches("select")) apply();
  });
  if (search) {
    search.addEventListener("input", () => {
      clearTimeout(timer);
      timer = setTimeout(apply, 450);
    });
    search.addEventListener("keydown", (event) => {
      if (event.key === "Enter") { event.preventDefault(); clearTimeout(timer); apply(); }
    });
    if (sessionStorage.getItem("fleet-search-focus") === "1") {
      sessionStorage.removeItem("fleet-search-focus");
      search.focus();
      search.setSelectionRange(search.value.length, search.value.length);
    }
  }
}
