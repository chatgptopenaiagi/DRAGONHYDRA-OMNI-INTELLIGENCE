package io.github.chatgptopenaiagi.omnicommunity;

import android.content.Context;
import android.database.Cursor;
import android.database.sqlite.SQLiteDatabase;
import android.database.sqlite.SQLiteStatement;
import java.io.*;
import java.time.Instant;
import java.util.*;
import org.json.*;

final class Knowledge implements Closeable {
    final SQLiteDatabase db;
    final File archive;
    final JSONArray missions;

    Knowledge(Context context) throws Exception {
        File dir = context.getFilesDir();
        archive = new File(dir, "sports-40001.sqlite3");
        if (!archive.exists()) {
            File temp = File.createTempFile("sports", ".part", dir);
            try (InputStream in = context.getAssets().open("sports.sqlite3");
                 OutputStream out = new FileOutputStream(temp)) {
                byte[] chunk = new byte[65536];
                int size;
                while ((size = in.read(chunk)) != -1) out.write(chunk, 0, size);
            }
            if (!temp.renameTo(archive)) throw new IOException("Could not install historical archive");
        }
        missions = new JSONArray(read(context.getAssets().open("missions.json"), 1000000));
        db = context.openOrCreateDatabase("research.sqlite3", Context.MODE_PRIVATE, null);
        db.execSQL("CREATE TABLE IF NOT EXISTS reports(id INTEGER PRIMARY KEY,created TEXT NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,star INTEGER DEFAULT 0)");
        db.execSQL("CREATE TABLE IF NOT EXISTS local_matches(date TEXT,league TEXT,season TEXT,home TEXT,away TEXT,hg INTEGER,ag INTEGER,source_id INTEGER DEFAULT -1,UNIQUE(league,season,home,away,date))");
        db.execSQL("ATTACH DATABASE ? AS archive", new Object[]{archive.getAbsolutePath()});
        db.execSQL("CREATE TEMP VIEW games AS SELECT date,league,season,home,away,hg,ag,source_id FROM archive.matches UNION ALL SELECT date,league,season,home,away,hg,ag,source_id FROM local_matches");
    }

    static String read(InputStream stream, int max) throws IOException {
        if (stream == null) throw new IOException("Could not open document");
        try (InputStream in = stream; ByteArrayOutputStream out = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[8192];
            int n;
            while ((n = in.read(buffer)) != -1) {
                if (out.size() + n > max) throw new IOException("Input exceeds " + max + " bytes");
                out.write(buffer, 0, n);
            }
            return new String(out.toByteArray(), java.nio.charset.StandardCharsets.UTF_8);
        }
    }

    JSONArray rows(String sql, String... args) throws JSONException {
        JSONArray rows = new JSONArray();
        try (Cursor cur = db.rawQuery(sql, args)) {
            while (cur.moveToNext()) {
                JSONObject row = new JSONObject();
                for (int i = 0; i < cur.getColumnCount(); i++) {
                    Object value;
                    switch (cur.getType(i)) {
                        case Cursor.FIELD_TYPE_INTEGER: value = cur.getLong(i); break;
                        case Cursor.FIELD_TYPE_FLOAT: value = cur.getDouble(i); break;
                        case Cursor.FIELD_TYPE_NULL: value = JSONObject.NULL; break;
                        default: value = cur.getString(i);
                    }
                    row.put(cur.getColumnName(i), value);
                }
                rows.put(row);
            }
        }
        return rows;
    }

    JSONObject summary() throws JSONException {
        return rows("SELECT count(*) AS matches,count(DISTINCT league) AS leagues,min(date) AS first,max(date) AS latest,round(avg(hg+ag),3) AS goals_per_match FROM games").getJSONObject(0);
    }

    JSONArray search(String query, String league, int offset) throws JSONException {
        String term = query.trim();
        String sql = "SELECT * FROM games WHERE (?='' OR league=?) AND (instr(lower(home),lower(?))>0 OR instr(lower(away),lower(?))>0 OR instr(date,?)>0) ORDER BY date DESC,league,home,away LIMIT 40 OFFSET ?";
        return rows(sql, league, league, term, term, term, Integer.toString(offset));
    }

    int ingest(String document) throws Exception {
        List<String[]> rows = Importer.parse(document);
        int added = 0;
        String identity = " WHERE date=? AND league=? AND season=? AND home=? AND away=?";
        try (SQLiteStatement insert = db.compileStatement("INSERT INTO local_matches(date,league,season,home,away,hg,ag) VALUES(?,?,?,?,?,?,?)")) {
            db.beginTransaction();
            try {
                for (String[] row : rows) {
                    Importer.validate(row);
                    String[] key = Arrays.copyOf(row, 5);
                    boolean exists = false;
                    for (String table : new String[]{"archive.matches", "local_matches"}) {
                        try (Cursor c = db.rawQuery("SELECT hg,ag FROM " + table + identity, key)) {
                            if (c.moveToFirst()) {
                                Market.check(c.getInt(0) == Integer.parseInt(row[5]) && c.getInt(1) == Integer.parseInt(row[6]), "Conflicting score for " + row[3] + " / " + row[4]);
                                exists = true;
                                break;
                            }
                        }
                    }
                    if (!exists) {
                        for (int i = 0; i < 5; i++) insert.bindString(i+1, row[i]);
                        insert.bindLong(6, Integer.parseInt(row[5]));
                        insert.bindLong(7, Integer.parseInt(row[6]));
                        insert.executeInsert();
                        added++;
                    }
                }
                db.setTransactionSuccessful();
            } finally { db.endTransaction(); }
        }
        return added;
    }

    void save(String title, String body) {
        db.execSQL("INSERT INTO reports(created,title,body) VALUES(?,?,?)", new Object[]{Instant.now().toString(), title, body});
    }
    void star(long id, boolean state) {
        db.execSQL("UPDATE reports SET star=? WHERE id=?", new Object[]{state ? 1 : 0,id});
    }
    @Override public void close() { db.close(); }
}
