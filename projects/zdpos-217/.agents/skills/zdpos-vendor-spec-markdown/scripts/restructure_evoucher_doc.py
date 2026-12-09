#!/usr/bin/env python3
"""Restructure eVoucher MD: preamble + §1–2 + §4 in Part-3 style; preserve §3 verbatim."""
from __future__ import annotations

import re
from pathlib import Path

from work_dir import get_work_dir

ROOT = get_work_dir()
MD = ROOT / "eVoucher_For_POS_v2.7.1_TW.md"
RAW = ROOT / "eVoucher_For_POS_v2.7.1_TW.md.raw"

NOISE = re.compile(
    r"^(說明|For Merchant|\d{1,2}/\d{2,3}|20\d{2}/\d{2}/\d{2}|46/49|47/49|48/49|49/49|\d{3})$"
)


def extract_section_3(text: str) -> str:
    start = text.index("## 3. API List and Description")
    end = text.index("## 4. Appendix")
    return text[start:end].rstrip() + "\n"


def is_code(line: str) -> bool:
    return bool(re.fullmatch(r"\d{4}", line))


def is_cjk_line(line: str) -> bool:
    if NOISE.match(line):
        return False
    return bool(re.search(r"[\u4e00-\u9fff]", line))


def is_en_line(line: str) -> bool:
    if NOISE.match(line):
        return False
    if is_cjk_line(line):
        return False
    if is_code(line):
        return False
    if line.startswith("4.") or line == "Response Code  Message":
        return False
    return bool(re.search(r"[A-Za-z]", line))


# PDF 雙欄經 markitdown 後順序常錯位；以下與 `eVoucher_For_POS_v2.7.1_TW.pdf` 第 47–49 頁人工對齊。
RESPONSE_CODES: list[tuple[str, str, str]] = [
    ("0000", "Success", "成功"),
    ("0001", "Account does not exist.", "序號不存在"),
    ("0002", "Account is blocked.", "序號已鎖定"),
    ("0003", "Account is not activated.", "序號尚未啟用"),
    ("0004", "Account is expired.", "序號已過期"),
    ("0006", "Account is trashed.", "序號已作廢"),
    ("0007", "Key does not exist.", "工作密鑰不存在"),
    ("0009", "No active acceptance loop.", "序號不能在此店使用"),
    ("0010", "Amount is insufficient.", "數量不足"),
    ("0011", "Channel does not exist.", "交易頻道不存在"),
    ("0013", "Shop does not exist.", "商店不存在"),
    ("0014", "Merchant does not exist.", "廠商不存在"),
    ("0016", "Restriction limit in date black List.", "此日期無法使用"),
    ("0017", "Restriction limit in day of weeks.", "這星期的這一天無法使用"),
    ("0019", "Voucher cannot reverse capture.", "此序號無法逆核銷"),
    ("0021", "Request is invalid.", "無效交易請求"),
    ("0022", "Maximum number of usage is reached.", "達到最大交易數量限制"),
    ("0024", "Terminal is blocked.", "終端已鎖定"),
    ("0025", "Shop is blocked.", "商店已鎖定"),
    ("0026", "Merchant is blocked.", "廠商已鎖定"),
    ("0027", "Tran ref does not exist.", "原交易不存在"),
    ("0028", "Reverse amount is invalid.", "逆核銷超過限制"),
    ("0030", "Tran ref is not capture.", "原交易不是 Redemption 交易"),
    ("0033", "Voucher is used.", "序號已經使用"),
    ("0034", "Voucher status is invalid.", "序號狀態無效"),
    ("0036", "Program does not exist.", "Program 不存在"),
    ("0037", "Reverse restriction exceeded.", "逆核銷受限"),
    ("0042", "Voucher cannot verify.", "序號無法驗證"),
    ("0043", "Voucher cannot enquire balance.", "序號無法查詢餘額"),
    ("0044", "Account is already activated.", "序號已經被啟用"),
    ("0045", "Account cannot activate.", "序號無法被啟用"),
    ("0051", "Product does not exist.", "商品不存在"),
    ("0061", "Tran ref has been reversed.", "此筆交易已經取消"),
    ("0065", "Program code is invalid.", "Program code 無效"),
    ("0066", "Merchant code is invalid.", "廠商代碼無效"),
    ("0067", "Terminal SSN is invalid.", "終端交易代號無效"),
    ("0068", "Terminal date time is invalid.", "終端交易日期時間無效"),
    ("0069", "Shop code is invalid.", "商店代碼無效"),
    ("0070", "Terminal code is invalid.", "終端代碼無效"),
    ("0071", "Tran type is invalid.", "交易種類無效"),
    ("0072", "Tran amount is invalid.", "交易數量無效"),
    ("0074", "Tran code ref is invalid.", "交易參照代碼無效"),
    ("0075", "Checksum is invalid.", "檢查碼無效"),
    ("0081", "Merchant Contract does not exist.", "廠商合約不存在"),
    ("0083", "Manage type is invalid.", "管理類交易種類無效"),
    ("0084", "Terminal date time is invalid.", "交易日期時間無效"),
    ("0085", "No transaction exists.", "所查交易不存在"),
    ("0086", "Encoding is invalid.", "編碼無效"),
    ("0090", "Invalid Tran Amount.", "兌換數量錯誤"),
    ("0113", "Merchant or shop is inactive.", "商店未開通"),
    ("0114", "Duplicate TerminalSSN.", "重複的 TerminalSSN"),
    ("9999", "Server exception.", "伺服器異常錯誤"),
]


def parse_response_codes_from_raw(raw: str) -> list[tuple[str, str, str]]:
    """Cross-check code order in .raw matches curated table."""
    idx = raw.index("4.1. Response Code")
    lines = [ln.strip() for ln in raw[idx:].splitlines()]
    raw_codes: list[str] = []
    seen_9999 = False
    for ln in lines:
        if ln == "Response Code  Message":
            continue
        if not is_code(ln):
            continue
        if ln == "9999":
            seen_9999 = True
            raw_codes.append(ln)
            continue
        if seen_9999:
            break
        raw_codes.append(ln)
    curated_codes = [c for c, _, _ in RESPONSE_CODES]
    if raw_codes != curated_codes:
        raise RuntimeError(
            f"Response code list drift: .raw has {len(raw_codes)} codes, "
            f"curated has {len(curated_codes)}; diff at first mismatch."
        )
    return list(RESPONSE_CODES)


def build_preamble() -> str:
    return """# eVoucher for POS API 規格書（v2.7.1 TW）

> **來源：** `eVoucher_For_POS_v2.7.1_TW.pdf`（Edenred Taiwan）  
> **分類：** 機密文件 — 僅供 POS 整合開發參考  
> **版本：** v2.7.1（TW）

| 項目 | 內容 |
| --- | --- |
| 發行 | Edenred Taiwan IT Team |
| 地址 | Rm. A1, 2F., No.106, Sec. 5, Xinyi Rd., Xinyi Dist., Taipei City 110, Taiwan (R.O.C.) |
| 電話 | +886 2 8786 0628 |
| 傳真 | +886 2 8789 4959 |
| 網站 | [http://www.edenred.com.tw](http://www.edenred.com.tw) |

### 文件留存警告（Warning）

若您誤收本文件，請立即銷毀並通知寄件人。除經正式核准之用途外，禁止任何形式的散布或揭露（全部或部分）。

若本文件版本高於您所持舊版，**新版本取代並作廢所有舊版**。收到本文件後請：

1. **銷毀**仍持有的較低版本；
2. 以本文件**取代**已銷毀之版本；
3. 對您複製交付之文件**強制**執行上述銷毀／取代規則；
4. 若依法須保留舊版，須確保較低版本**不再被使用**。

## 文件導覽

- [1. Introduction](#1-introduction)
  - [1.1 Purpose](#11-purpose)
- [2. Principles](#2-principles)
  - [2.1 Security Principles](#21-security-principles)
  - [2.1.1 Do Transaction Request](#211-do-transaction-request)
  - [2.1.2 Do Batch Transaction Request](#212-do-batch-transaction-request)
  - [2.1.3 Manage Terminal Request](#213-manage-terminal-request)
- [3. API List and Description](#3-api-list-and-description)
  - [3.1 Sign In](#31-sign-in--簽入) · [3.2 Redeem](#32-redeem--電子兌換券兌換) · [3.3 Reverse](#33-reverse-redemption--取消兌換)
  - [3.4 Batch Query](#34-do-batch-query-last-transaction-request--查詢前次交易) · [3.5 Verify](#35-verify-account--驗證序號) · [3.6 Test POS](#36-test-pos--測試-pos-連線) · [3.7 Sign Out](#37-sign-out--簽出)
- [4. Appendix](#4-appendix)
  - [4.1 Response Code](#41-response-code)

---

"""


def build_section_1() -> str:
    return """## 1. Introduction

### 1.1. Purpose

本文件列出並說明 POS 與宜睿 eVoucher 平台整合所需之介面與安全規則。實作細節（欄位、Regex、SOAP 範例）以 [第 3 節 API](#3-api-list-and-description) 為準；Checksum 與加解密則以 [第 2.1 節](#21-security-principles) 為準。

"""


def build_section_2() -> str:
    return """## 2. Principles

```mermaid
flowchart TB
  L1["Level 1: HTTPS / TLS 1.2+"]
  L2["Level 2: Checksum（MD5 → Hex）"]
  L3["Level 3: 券號 3-DES + Base64"]
  L1 --> L2 --> L3
```

### 2.1. Security Principles

系統安全分兩類機制：

| 機制 | 說明 |
| --- | --- |
| **Checksum** | 每筆交易以 MD5 計算請求／回應完整性，輸出為 **32 字元 Hex**（UTF-8 字串拼接後雜湊）。 |
| **券號加密** | `AccountNumber` 以當日 **WorkKey**（3-DES）加密後再 **Base64**；WorkKey 由 [3.1 Sign In](#31-sign-in--簽入) 取得。文件中 Key 皆以 **Hex String** 表示。 |

**3-DES（16 bytes Hex = A Key 8B + B Key 8B）**

| 方向 | 步驟（IV = B Key） |
| --- | --- |
| 加密 | A 加密（CBC + PKCS7）→ B 解密（CBC no padding）→ A 加密（CBC no padding） |
| 解密 | A 解密（CBC no padding）→ B 加密（CBC no padding）→ A 解密（CBC + PKCS7） |

範例 Key：`5F856534D0C9BC10A1E92195BBC6FB26`（`5F856534D0C9BC10` = A，`A1E92195BBC6FB26` = B）。

#### 2.1.1. Do Transaction Request

適用：`DoTransaction` 下所有交易（**不含**簽入／簽出）。對應 API：[3.2 Redeem](#32-redeem--電子兌換券兌換)、[3.3 Reverse](#33-reverse-redemption--取消兌換)、[3.4 Batch](#34-do-batch-query-last-transaction-request--查詢前次交易)、[3.5 Verify](#35-verify-account--驗證序號)、[3.6 Test POS](#36-test-pos--測試-pos-連線)。

##### Checksum（Request）

欄位以 `=` 串接（**連續 `=` 表示空欄位**，如 `ShopCode`／`TranCodeRef` 可為空）：

```
AccountNumber=Channel=MerchantCode=ProgramCode=ShopCode==TerminalSSN=TranAmount=TranCodeRef=TranTerminalDateTime=TranType=WorkKey
```

> **逆核銷**時 `TranCodeRef` 帶原交易 `TranCode`；一般兌換等欄位為空時仍保留 `=` 位置（見各節 Staging 範例）。

##### 注意事項

| 項目 | 規則 |
| --- | --- |
| AccountNumber | 平文字串參與 Checksum；SOAP 內為 3-DES + Base64 密文 |
| TerminalSSN | **當日唯一** |
| Encoding | Checksum 輸入為 **UTF-8** |

##### Staging 範例（Checksum 試算）

| Name | Value |
| --- | --- |
| AccountNumber | `1087679` |
| Channel | `50` |
| MerchantCode | `000000000000001` |
| ProgramCode | `00001` |
| ShopCode | （空） |
| TerminalSSN | `20150202035500485244` |
| TranAmount | `1` |
| TranCodeRef | （空） |
| TranTerminalDateTime | `20150202035500` |
| TranType | `101` |
| WorkKey | `07DA0628C92FA8BD4EE9D8B72F4BCB50` |

```
1087679=50=000000000000001=00001===20150202035500485244=1==20150202035500=101=07DA0628C92FA8BD4EE9D8B72F4BCB50
```

MD5 → **`15e29b9e1c3dfdc3ec45a1d84020f587`**

密文範例：`1087679` → Base64 `IVGJKswtk1Q=`

##### 附錄：完整 SOAP（Request）

與規格書 2.1.1 範例相同；欄位語意見 [3.2 Redeem — Request](#322-request)。

```xml
<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/">
  <s:Body>
    <DoTransaction xmlns="http://ticketxpress.com.tw/">
      <req xmlns:d4p1="http://schemas.datacontract.org/2004/07/eVoucher.Authorization.Common"
           xmlns:i="http://www.w3.org/2001/XMLSchema-instance">
        <d4p1:AccountNumber>IVGJKswtk1Q=</d4p1:AccountNumber>
        <d4p1:Channel>50</d4p1:Channel>
        <d4p1:Checksum>15e29b9e1c3dfdc3ec45a1d84020f587</d4p1:Checksum>
        <d4p1:Encoding>UTF8</d4p1:Encoding>
        <d4p1:MerchantCode>000000000000001</d4p1:MerchantCode>
        <d4p1:ProgramCode>00001</d4p1:ProgramCode>
        <d4p1:Rsv1 i:nil="true" />
        <d4p1:Rsv2 i:nil="true" />
        <d4p1:Rsv3 i:nil="true" />
        <d4p1:ShopCode i:nil="true" />
        <d4p1:TerminalCode i:nil="true" />
        <d4p1:TerminalSSN>20150202035500485244</d4p1:TerminalSSN>
        <d4p1:TranAmount>1</d4p1:TranAmount>
        <d4p1:TranCodeRef i:nil="true" />
        <d4p1:TranTerminalDateTime>20150202035500</d4p1:TranTerminalDateTime>
        <d4p1:TranType>101</d4p1:TranType>
        <d4p1:Version i:nil="true" />
      </req>
    </DoTransaction>
  </s:Body>
</s:Envelope>
```

##### Checksum（Response）

```
ResponseCode=TranCode=ExternalProductCode=ProductName=WorkKey=TerminalSSN
```

範例（UTF-8）：

```
0000=0000100000000000000120150202001216109==布加迪-威航=07DA0628C92FA8BD4EE9D8B72F4BCB50=20150202035500485244
```

MD5 → **`7c1e59f0aa64501fbaa4afd76fdd68fd`**（須與回應 `Checksum` 一致；規格書舊版偶有 `TerminalSSn` 拼寫，以 **TerminalSSN** 實作為準）。

##### 附錄：完整 SOAP（Response）

```xml
<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/">
  <s:Body>
    <DoTransactionResponse xmlns="http://ticketxpress.com.tw/">
      <DoTransactionResult xmlns:a="http://schemas.datacontract.org/2004/07/eVoucher.Authorization.Common"
                           xmlns:i="http://www.w3.org/2001/XMLSchema-instance">
        <a:Balance>0</a:Balance>
        <a:Checksum>7c1e59f0aa64501fbaa4afd76fdd68fd</a:Checksum>
        <a:ExpireDateTime>39990101080000</a:ExpireDateTime>
        <a:ExternalProductCode i:nil="true" />
        <a:Message>Success</a:Message>
        <a:ProductName>布加迪-威航</a:ProductName>
        <a:ResponseCode>0000</a:ResponseCode>
        <a:ServerDate>20150202</a:ServerDate>
        <a:ServerTime>155852</a:ServerTime>
        <a:TranCode>0000100000000000000120150202001216109</a:TranCode>
      </DoTransactionResult>
    </DoTransactionResponse>
  </s:Body>
</s:Envelope>
```

#### 2.1.2. Do Batch Transaction Request

批次兌換／查詢：單次請求多筆券號，**部分失敗不影響其他筆成功**。欄位分隔與 [3.4](#34-do-batch-query-last-transaction-request--查詢前次交易) 一致。

##### 管線分隔（`|`）

| 欄位 | 多筆格式 |
| --- | --- |
| AccountNumber | `cipher1|cipher2|` |
| TerminalSSN | `ssn1|ssn2|` |
| TranAmount | `amt1|amt2|` |
| Checksum | **每筆各自** MD5 後以 `|` 串接（非整包一次 MD5） |

其餘共用欄位（`MerchantCode`、`TranType`、`TranTerminalDateTime` 等）規則同 [2.1.1](#211-do-transaction-request)。

##### Sending request（批次服務）

| 項目 | 值 |
| --- | --- |
| Staging URL | `https://stage-posapi2.tixpress.tw/BatchPosProxyService.svc` |
| SOAPAction | `http://ticketxpress.com.tw/IBatchPosProxy/DoTransaction` |
| Content-Type | `text/xml` |
| Method | `POST` |

##### 附錄：完整 SOAP（Request — 兩筆）

以下與規格書 2.1.2 範例相同；`AccountNumber`／`TerminalSSN`／`TranAmount`／`Checksum` 以 `|` 分隔兩筆，結尾保留 `|`。

```xml
<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/"
                   xmlns:SOAP-ENC="http://schemas.xmlsoap.org/soap/encoding/"
                   xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                   xmlns:xsd="http://www.w3.org/2001/XMLSchema"
                   xmlns:m0="http://schemas.datacontract.org/2004/07/eVoucher.Authorization.Common">
  <SOAP-ENV:Body>
    <m:DoTransaction xmlns:m="http://ticketxpress.com.tw/">
      <m:transactionRequestIn>
        <m0:AccountNumber>1OfyC2gwiWu8mjbqEuRVfQ==|fM7TqUdCHDLk0BS/pzHemw==|</m0:AccountNumber>
        <m0:Channel>50</m0:Channel>
        <m0:Checksum>d9b21e8cb0d98cbbaeee3b1d3abc307e|52d2350ad365c8655d061014b10be248|</m0:Checksum>
        <m0:Encoding xsi:nil="true" />
        <m0:MerchantCode>000000000000001</m0:MerchantCode>
        <m0:ProgramCode>00001</m0:ProgramCode>
        <m0:ShopCode>0000000093</m0:ShopCode>
        <m0:TerminalSSN>20140421103000339450|20140421103000967102|</m0:TerminalSSN>
        <m0:TranAmount>1|1|</m0:TranAmount>
        <m0:TranTerminalDateTime>20140421103000</m0:TranTerminalDateTime>
        <m0:TranType>101</m0:TranType>
      </m:transactionRequestIn>
    </m:DoTransaction>
  </SOAP-ENV:Body>
</SOAP-ENV:Envelope>
```

##### 附錄：完整 SOAP（Response — 兩筆）

```xml
<s:Envelope xmlns:s="http://schemas.xmlsoap.org/soap/envelope/">
  <s:Body>
    <DoTransactionResponse xmlns="http://ticketxpress.com.tw/">
      <DoTransactionResult xmlns:a="http://schemas.datacontract.org/2004/07/eVoucher.Authorization.Common"
                           xmlns:i="http://www.w3.org/2001/XMLSchema-instance">
        <a:Balance>0|0|</a:Balance>
        <a:Checksum>c6adb746087a7e3d9fbe76681b870b77|692a2d94d84c37756883ea029d2d3f07|</a:Checksum>
        <a:ExpireDateTime>39990101080000|39990101080000|</a:ExpireDateTime>
        <a:ExternalProductCode />
        <a:Message>Success|Success|</a:Message>
        <a:ProductName>Effective Java (2nd Edition) </a:ProductName>
        <a:ResponseCode>0000|0000|</a:ResponseCode>
        <a:ServerDate>20150318</a:ServerDate>
        <a:ServerTime>152908</a:ServerTime>
        <a:TranCode>0000100000000000000120150318001222231|0000100000000000000120150318001222232|</a:TranCode>
      </DoTransactionResult>
    </DoTransactionResponse>
  </s:Body>
</s:Envelope>
```

##### Response 多筆欄位

以下欄位回傳值以 `|` 分隔，筆數與請求一致：

`Balance`、`Checksum`、`ExpireDateTime`、`Message`、`ResponseCode`、`TranCode`

#### 2.1.3. Manage Terminal Request

適用：**簽入／簽出**（[3.1](#31-sign-in--簽入)、[3.7](#37-sign-out--簽出)）。使用 **SecurityKey**（非 WorkKey）。

##### Checksum（Request）

```
Channel=MerchantCode=ProgramCode=ShopCode=TerminalCode=TerminalSSN=ManageTerminalDateTime=ManageType=SecurityKey
```

> 簽入範例中 `ShopCode`、`TerminalCode` 常為空：以連續 `=` 表示（`...=00001===20150202025300485244=...`）。

##### Staging 範例（Checksum 試算）

| Name | Value |
| --- | --- |
| Channel | `50` |
| MerchantCode | `000000000000001` |
| ProgramCode | `00001` |
| ShopCode / TerminalCode | （空） |
| TerminalSSN | `20150202025300485244` |
| ManageTerminalDateTime | `20150202025300` |
| ManageType | `101` |
| SecurityKey | `5F856534D0C9BC10A1E92195BBC6FB26` |

```
50=000000000000001=00001===20150202025300485244=20150202025300=101=5F856534D0C9BC10A1E92195BBC6FB26
```

MD5 → **`0b6634c7c79f9d090d1ccd677de4abff`**

##### Checksum（Response — Sign In）

```
ResponseCode=WorkKey=SecurityKey=TerminalSSN
```

範例：`0000=07DA0628C92FA8BD4EE9D8B72F4BCB50=5F856534D0C9BC10A1E92195BBC6FB26=20150202025300485244` → MD5 須等於回應 `Checksum`。

回應 `WorkKey`（Base64）須以 3-DES 解密後得到當日 Hex WorkKey（範例明文 `07DA0628C92FA8BD4EE9D8B72F4BCB50`）。

##### Checksum（Response — Sign Out）

簽出無 WorkKey：

```
ResponseCode==SecurityKey=TerminalSSN
```

---

"""


def build_section_4(rows: list[tuple[str, str, str]]) -> str:
    lines = [
        "## 4. Appendix",
        "",
        "### 4.1. Response Code",
        "",
        "實作時請對照 `Message`／`ResponseCode`；下表整理 PDF 第 47–49 頁中英訊息。",
        "",
        "| Code | Message (EN) | Message (ZH) |",
        "| --- | --- | --- |",
    ]
    for code, en, zh in rows:
        en = en.replace("|", "\\|")
        zh = zh.replace("|", "\\|")
        lines.append(f"| `{code}` | {en} | {zh} |")
    lines.append("")
    return "\n".join(lines)


def main() -> None:
    text = MD.read_text(encoding="utf-8")
    section_3 = extract_section_3(text)
    raw = RAW.read_text(encoding="utf-8")
    codes = parse_response_codes_from_raw(raw)

    out = (
        build_preamble()
        + build_section_1()
        + build_section_2()
        + section_3
        + build_section_4(codes)
    )
    MD.write_text(out, encoding="utf-8")
    print(f"Wrote {MD} ({len(out)} bytes, {len(codes)} response codes)")


if __name__ == "__main__":
    main()