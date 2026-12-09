# Part 3 API 章節樣式（eVoucher）

每支 API（3.1–3.7）盡量一致：

1. `### 3.x.` 標題（中英）
2. `#### 3.x.1 Precondition` — bullet
3. `#### 3.x.2 [Request]` — Service 表（Production / Staging URL、SOAPAction）
4. `##### Input Property` — `| Name | Data Type | Data Format | Required | Comments |`
5. `##### Staging 範例參數` / `##### Checksum（Request）` — fenced formula + MD5 範例
6. `#### 3.x.3 [Sending request]` — HTTP 表 + ` ```xml ` SOAP
7. `#### 3.x.4 [Response]` — `##### Output Property` + Response Checksum
8. `#### 3.x.5 [Check Message Validity]` — 交叉引用 3.x.4 Checksum

## Checksum 公式錨點

| 情境 | 公式 |
| --- | --- |
| DoTransaction Request | `AccountNumber=Channel=MerchantCode=ProgramCode=ShopCode==TerminalSSN=TranAmount=TranCodeRef=...` |
| Redeem 無 TranCodeRef | `TranAmount` 與 `TranTerminalDateTime` 之間為 `==` |
| ManageTerminal | `Channel=MerchantCode=ProgramCode=ShopCode=...=SecurityKey` |
| Sign Out Response | `ResponseCode==SecurityKey=TerminalSSN` |

## Response Code §4.1

PDF 雙欄在機械擷取時會錯序 → 維護 `RESPONSE_CODES` 常數（`restructure_evoucher_doc.py`），並以 `.md.raw` code 順序做 drift check。