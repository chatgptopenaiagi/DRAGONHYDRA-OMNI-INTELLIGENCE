package io.github.chatgptopenaiagi.omnicommunity;

import java.time.LocalDate;
import java.util.*;
import org.json.*;

final class Importer {
    static final String[] FIELDS = {"date","league","season","home","away","hg","ag"};
    private static final int LIMIT = 5000;

    static List<String[]> parse(String doc) throws JSONException {
        String text = doc.trim();
        if (text.startsWith("\uFEFF")) text = text.substring(1).trim();
        if (text.startsWith("[") || text.startsWith("{")) {
            JSONArray array = text.startsWith("[") ? new JSONArray(text) : new JSONObject(text).getJSONArray("matches");
            Market.check(array.length() <= LIMIT, "Import at most 5,000 matches per document");
            List<String[]> rows = new ArrayList<>();
            for (int i = 0; i < array.length(); i++) {
                JSONObject item = array.getJSONObject(i);
                String[] values = new String[FIELDS.length];
                for (int j = 0; j < values.length; j++) {
                    Market.check(!item.isNull(FIELDS[j]), "Missing " + FIELDS[j]);
                    values[j] = item.getString(FIELDS[j]).trim();
                }
                rows.add(values);
            }
            return rows;
        }
        List<List<String>> records = csv(text);
        Market.check(!records.isEmpty(), "Missing CSV header");
        List<String> header = records.remove(0);
        int[] indices = new int[FIELDS.length];
        for (int j = 0; j < indices.length; j++) {
            indices[j] = header.indexOf(FIELDS[j]);
            Market.check(indices[j] >= 0 && indices[j] == header.lastIndexOf(FIELDS[j]), "Missing or repeated column " + FIELDS[j]);
        }
        List<String[]> rows = new ArrayList<>();
        for (List<String> record : records) {
            Market.check(record.size() == header.size(), "CSV column count differs from header");
            String[] values = new String[FIELDS.length];
            for (int j = 0; j < values.length; j++) values[j] = record.get(indices[j]).trim();
            rows.add(values);
        }
        return rows;
    }

    static List<List<String>> csv(String text) {
        List<List<String>> records = new ArrayList<>();
        List<String> row = new ArrayList<>();
        StringBuilder field = new StringBuilder();
        boolean quoted = false, closed = false;
        for (int i = 0; i <= text.length(); i++) {
            char c = i == text.length() ? '\n' : text.charAt(i);
            if (quoted) {
                if (c == '"') {
                    if (i + 1 < text.length() && text.charAt(i+1) == '"') { field.append('"'); i++; }
                    else { quoted = false; closed = true; }
                } else field.append(c);
            } else if (c == ',' || c == '\r' || c == '\n') {
                if (c == '\r' && i + 1 < text.length() && text.charAt(i+1) == '\n') i++;
                row.add(field.toString()); field.setLength(0); closed = false;
                if (c != ',') {
                    if (row.size() != 1 || !row.get(0).trim().isEmpty()) records.add(row);
                    row = new ArrayList<>();
                    Market.check(records.size() <= LIMIT + 1, "Import at most 5,000 matches per document");
                }
            } else if (!closed && field.length() == 0 && c == '"') quoted = true;
            else { Market.check(!closed && c != '"', "Malformed quoted CSV field"); field.append(c); }
        }
        Market.check(!quoted, "Unclosed CSV field");
        return records;
    }

    static void validate(String[] row) {
        for (String field : row) Market.check(!field.isEmpty() && field.length() <= 160 && !field.matches("(?s).*\\p{Cntrl}.*"), "Invalid match field");
        Market.check(row[0].matches("[0-9]{4}-[0-9]{2}-[0-9]{2}"), "Use YYYY-MM-DD dates");
        LocalDate.parse(row[0]);
        Market.check(!row[3].equalsIgnoreCase(row[4]), "Teams must differ");
        for (int i = 5; i < 7; i++) Market.check(row[i].matches("[0-9]{1,2}"), "Goals must be whole numbers from 0 to 99");
    }
}
