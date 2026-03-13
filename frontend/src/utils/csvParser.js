/**
 * CSV Parser for Task Manager
 * 設定駆動型パーサー: フォーマット変更時は ServiceConfigs を修正してください
 */

// ==========================================
// 1. サービス定義 (設定)
// ==========================================
// colMap: { date: 列番号, description: 列番号, ... } (0始まり)
// type: 
//   'expense_only': 支出のみ (カードなど)。金額がマイナスの場合は返金(収入)扱いとするかはロジック次第
//   'separate': 入金列と出金列が分かれている (銀行など)
//   'signed': 金額列が1つで、プラス/マイナスで収支を判定する (電子マネーなど)

const ServiceConfigs = {
    // --- 1. スマホ決済・電子マネー ---
    paypay: {
        name: 'PayPay (アプリ出力)',
        encoding: 'UTF-8',
        startRow: 1, // ヘッダー1行スキップ
        type: 'paypay_special', // 専用ロジック(列が変動しやすいため)
    },
    mobile_suica: {
        name: 'モバイルSuica (SF利用履歴)',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'separate',
        // 日付, 種別, 利用場所, 種別, 支払い, 預り, 残額
        colMap: { date: 0, description: 2, expense: 4, income: 5 }
    },
    au_pay: {
        name: 'au PAY (Web履歴)',
        encoding: 'UTF-8', // ツール等によるためUTF-8と仮定(要調整)
        startRow: 1,
        type: 'signed',
        // 日付, 利用店舗, 金額(支出はマイナス等の想定)
        colMap: { date: 0, description: 1, amount: 2 }
    },

    // --- 2. クレジットカード (基本は支出のみ) ---
    rakuten_card: {
        name: '楽天カード',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'expense_only',
        // 利用日(0), 利用店名(1), 利用者(2), 支払方法(3), 利用金額(4)
        colMap: { date: 0, description: 1, amount: 4 }
    },
    smbc_card: { // Vpass
        name: '三井住友カード (Vpass)',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'expense_only',
        // ご利用日(0), ご利用店名(1), ... , ご利用金額(5) or (6) ※フォーマットにより異なるため代表的な値
        colMap: { date: 0, description: 1, amount: 6 } 
    },
    jcb_card: {
        name: 'JCBカード',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'expense_only',
        // ご利用日(0), ご利用先(1), ..., ご利用金額(5)
        colMap: { date: 0, description: 1, amount: 5 }
    },
    epos_card: {
        name: 'エポスカード',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'expense_only',
        // 利用日(0), 利用場所(1), ..., 支払金額(4)
        colMap: { date: 0, description: 1, amount: 4 }
    },
    aeon_card: {
        name: 'イオンカード',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'expense_only',
        // 利用日(0), 利用明細(1), ..., 利用金額(5)
        colMap: { date: 0, description: 1, amount: 5 }
    },
    saison_card: {
        name: 'セゾンカード (Netアンサー)',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'expense_only',
        // 利用日(0), 利用店名(1), ..., 利用金額(5)
        colMap: { date: 0, description: 1, amount: 5 }
    },
    mufg_card: {
        name: '三菱UFJカード',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'expense_only',
        // 利用日(0), 利用店名(1), ..., 金額(5)
        colMap: { date: 0, description: 1, amount: 5 }
    },

    // --- 3. 銀行 (入出金別) ---
    mufg_bank: {
        name: '三菱UFJ銀行',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'separate',
        // 日付(0), 摘要(1), 摘要内容(2), 支払い(3), 預かり(4)
        colMap: { date: 0, description: 1, description_sub: 2, expense: 3, income: 4 }
    },
    smbc_bank: {
        name: '三井住友銀行',
        encoding: 'Shift_JIS',
        startRow: 0, // ヘッダーが無い場合が多い
        type: 'separate',
        // 年月日(0), お取扱内容(1), お出金(2), お入金(3)
        colMap: { date: 0, description: 1, expense: 2, income: 3 }
    },
    mizuho_bank: {
        name: 'みずほ銀行',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'separate',
        // 取引日(1), 取引内容(2), お引出し(3), お預入れ(4) ※0は空欄等の場合あり要調整
        colMap: { date: 1, description: 2, expense: 3, income: 4 }
    },
    jp_bank: {
        name: 'ゆうちょ銀行 (ダイレクト)',
        encoding: 'Shift_JIS', // 以前はCSVでなくWebコピー推奨だったがCSV対応と仮定
        startRow: 1,
        type: 'separate',
        // 送金日(0), 入出金(1)※文字列判別が必要かも, 取扱店(2), 金額(3)... 
        // 形式が特殊なため 'separate_col_type' でなく専用ロジック化も検討すべきだが、
        // ここでは一般的な「入金列」「出金列」がある前提の設定にしておく
        colMap: { date: 0, description: 2, expense: 3, income: 4 } 
    },
    rakuten_bank: {
        name: '楽天銀行',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'separate',
        // 取引日(0), 入出金（円）(1) ※プラスマイナス表記, 取引内容(2)
        // 実は符号付き1列パターンの場合が多い
        type: 'signed',
        colMap: { date: 0, amount: 1, description: 3 } // 2は残高などの場合あり
    },
    sbi_bank: {
        name: '住信SBIネット銀行',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'separate',
        // 日付(0), 内容(1), 出金金額(2), 入金金額(3)
        colMap: { date: 0, description: 1, expense: 2, income: 3 }
    },
    jibun_bank: {
        name: 'auじぶん銀行',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'separate',
        // 日付(0), 内容(1), 支払額(2), 入金額(3)
        colMap: { date: 0, description: 1, expense: 2, income: 3 }
    },
    sony_bank: {
        name: 'ソニー銀行',
        encoding: 'Shift_JIS',
        startRow: 1,
        type: 'separate',
        // 取引日(0), 取引内容(1), お支払(2), お受取(3)
        colMap: { date: 0, description: 1, expense: 2, income: 3 }
    },
    
    // --- その他 ---
    general: {
        name: '汎用 (日付,種別,金額,内容,タグ)',
        encoding: 'UTF-8',
        startRow: 0,
        type: 'general'
    }
};

// 外部公開用リスト
export const SERVICES = Object.keys(ServiceConfigs).map(key => ({
    id: key,
    name: ServiceConfigs[key].name,
    encoding: ServiceConfigs[key].encoding
}));


// ==========================================
// 2. 解析ロジック (Engine)
// ==========================================

export const parseCSV = (serviceId, csvText) => {
    const config = ServiceConfigs[serviceId];
    if (!config) throw new Error("未対応のサービスです");

    // 改行コード統一
    const lines = csvText.replace(/\r\n/g, '\n').replace(/\r/g, '\n').split('\n');
    
    // データ行の抽出
    const start = config.startRow || 0;
    const validLines = lines.slice(start).filter(line => line.trim() !== '');

    const results = [];

    validLines.forEach(line => {
        const cols = splitCSVLine(line);
        if (cols.length < 2) return; // 明らかにおかしい行はスキップ

        try {
            let item = null;

            if (config.type === 'paypay_special') {
                item = parsePayPayRow(cols);
            } else if (config.type === 'general') {
                item = parseGeneralRow(cols);
            } else {
                item = parseCommonRow(cols, config);
            }

            if (item && item.amount > 0 && item.date) {
                results.push(item);
            }
        } catch (e) {
            // 解析エラーの行はスキップ（ログに出す等してもよい）
            console.warn("Row parse error:", e, line);
        }
    });

    return results.sort((a, b) => new Date(a.date) - new Date(b.date));
};


// --- 行解析ロジック ---

// 1. 共通パーサー (設定に基づく)
const parseCommonRow = (cols, config) => {
    const map = config.colMap;
    const dateStr = cols[map.date];
    
    // 説明文 (メイン + サブ)
    let desc = cols[map.description] || '';
    if (map.description_sub !== undefined && cols[map.description_sub]) {
        desc += ' ' + cols[map.description_sub];
    }

    let type = 'expense';
    let amount = 0;

    if (config.type === 'separate') {
        // 入金列と出金列が別々
        const expenseVal = parseAmount(cols[map.expense]);
        const incomeVal = parseAmount(cols[map.income]);
        
        if (expenseVal > 0) {
            type = 'expense';
            amount = expenseVal;
        } else if (incomeVal > 0) {
            type = 'income';
            amount = incomeVal;
        } else {
            return null; // 金額0は除外
        }
    } else if (config.type === 'expense_only') {
        // 支出のみ (カードなど)
        amount = parseAmount(cols[map.amount]);
        type = 'expense';
        // マイナス金額は返金として扱うならここで income に切り替えるロジックを入れる
    } else if (config.type === 'signed') {
        // 符号付き (プラスは収入、マイナスは支出、あるいはその逆)
        // ※ 銀行CSVの仕様によるが、ここでは「プラス=入金」「マイナス=出金」と仮定
        //   もし逆なら amount * -1 する等の調整が必要
        const rawVal = parseAmount(cols[map.amount], true); // true=keep sign
        if (rawVal < 0) {
            type = 'expense';
            amount = Math.abs(rawVal);
        } else {
            type = 'income';
            amount = rawVal;
        }
    }

    const date = normalizeDate(dateStr);
    if (!date) return null;

    return {
        date,
        type,
        amount,
        description: desc || config.name,
        tags: determineTag(config.name),
        is_deductible: false,
        expense_category: ''
    };
};

// 2. PayPay専用 (列可変対応のため個別化推奨だが、今回は簡易実装)
const parsePayPayRow = (cols) => {
    // 列: [3]日時, [4]場所, [5]金額 を基本とするが、
    // 「ステータス」列などが変動する場合があるため、
    // "yyyy/mm/dd hh:mm" 形式の列を探して日付とする簡易探索を入れる
    
    let dateIdx = -1;
    // 最初の数カラムから日付っぽいものを探す
    for(let i=0; i<cols.length; i++) {
        if (cols[i].match(/^\d{4}[\/\-]\d{1,2}[\/\-]\d{1,2}/)) {
            dateIdx = i;
            break;
        }
    }
    if (dateIdx === -1) return null;

    // 日付の次の列が場所、その次が金額のケースが多い
    const dateStr = cols[dateIdx];
    const desc = cols[dateIdx + 1];
    const amountStr = cols[dateIdx + 2];

    const amount = parseAmount(amountStr);
    
    return {
        date: normalizeDate(dateStr),
        type: 'expense', // 基本支出
        amount,
        description: desc || 'PayPay',
        tags: 'PayPay',
        is_deductible: false,
        expense_category: ''
    };
};

// 3. 汎用パーサー
const parseGeneralRow = (cols) => {
    // 0:date, 1:type, 2:amount, 3:desc, 4:tags
    if (cols.length < 3) return null;
    const date = normalizeDate(cols[0]);
    const type = (cols[1].toLowerCase().includes('in')) ? 'income' : 'expense';
    const amount = parseAmount(cols[2]);
    
    if (!date) return null;
    return {
        date,
        type,
        amount,
        description: cols[3] || '',
        tags: cols[4] || '',
        is_deductible: false,
        expense_category: ''
    };
};


// --- Utilities ---

// "1,200" -> 1200
const parseAmount = (str, keepSign = false) => {
    if (!str) return 0;
    // 全角数字を半角に、カンマ除去
    const clean = str.replace(/[０-９]/g, s => String.fromCharCode(s.charCodeAt(0) - 0xFEE0))
                     .replace(/,/g, '')
                     .replace(/円/g, '')
                     .trim();
    const val = parseInt(clean, 10);
    if (isNaN(val)) return 0;
    return keepSign ? val : Math.abs(val);
};

// ダブルクォート処理付きCSV分割
const splitCSVLine = (line) => {
    const matches = line.match(/(".*?"|[^",\s]+)(?=\s*,|\s*$)/g) || [];
    return matches.map(m => m.replace(/^"|"$/g, '').trim());
};

// 日付正規化 (YYYY-MM-DD)
const normalizeDate = (dateStr) => {
    if (!dateStr) return null;
    // YYYY年MM月DD日 対応
    let s = dateStr.replace(/[年月]/g, '/').replace(/日/g, '');
    
    // H29.1.1 などの和暦対応が必要な場合はここにロジック追加
    
    const d = new Date(s);
    if (isNaN(d.getTime())) return null;
    return d.toISOString().split('T')[0];
};

// デフォルトタグ推定
const determineTag = (serviceName) => {
    if (serviceName.includes('Suica')) return '交通費';
    if (serviceName.includes('カード')) return 'クレジットカード';
    if (serviceName.includes('銀行')) return '銀行振込/引落';
    return '';
};
