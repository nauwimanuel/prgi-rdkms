# Hasil Pengujian Otomatis PRGI-RDKMS

- Waktu eksekusi: 05/12/2026 05:50 WIB
- Lingkungan: Python 3.13.18, Django 5.1.15, Linux
- Jumlah uji: 36 (durasi 30.482 detik)
- Status akhir: SEMUA LULUS

| No | Modul uji | Kelas | Uji | Deskripsi | Hasil |
|---|---|---|---|---|---|
| 1 | test_acceptance | U01_DaftarAset | `test_U01_daftar_aset_metadata_lengkap_tersimpan_sebagai_draf` | U-01 (F-01): aset tersimpan, tertaut ke penelitian asal, metadata berstatus Draf. | Lulus |
| 2 | test_acceptance | U02_KolomWajibKosong | `test_U02_kolom_wajib_kosong_ditolak_dan_kolom_ditunjukkan` | U-02 (F-01): penyimpanan ditolak; kolom yang perlu dilengkapi ditandai. | Lulus |
| 3 | test_acceptance | U02_KolomWajibKosong | `test_U02b_periode_tidak_valid_ditolak_dengan_pesan_di_kolom` | U-02 (aturan domain): tanggal akhir lebih awal dari tanggal mulai ditolak. | Lulus |
| 4 | test_acceptance | U03_TerbukaSetelahValid | `test_U03_terbuka_ditolak_saat_draf_lalu_diterima_setelah_valid` | U-03 (F-02, T4): Terbuka ditolak saat metadata Draf, diterima setelah Valid. | Lulus |
| 5 | test_acceptance | U03_TerbukaSetelahValid | `test_U03b_peran_tidak_berwenang_tidak_bisa_mengubah_klasifikasi` | U-03: peneliti lain (bukan pemilik) tidak dapat mengubah klasifikasi. | Lulus |
| 6 | test_acceptance | U04_Pencarian | `test_U04_hasil_relevan_sesuai_hak_akses` | U-04 (F-03): pencarian 'pesisir' + wilayah memberi hasil seperti Gambar 3.1 Tugas 4. | Lulus |
| 7 | test_acceptance | U04_Pencarian | `test_U04b_pemilik_melihat_aset_draf_miliknya` | U04b pemilik melihat aset draf miliknya | Lulus |
| 8 | test_acceptance | U04_Pencarian | `test_U04c_pencarian_tanpa_hasil_memberi_pesan_jelas` | U04c pencarian tanpa hasil memberi pesan jelas | Lulus |
| 9 | test_acceptance | U05_AksesDatasetTerbuka | `test_U05_pengajuan_ke_dataset_terbuka_ditolak_T1` | U-05 (F-04, T1): pengajuan akses ke dataset Terbuka ditolak. | Lulus |
| 10 | test_acceptance | U06_KeputusanWajibAlasan | `test_U06_keputusan_tanpa_alasan_ditolak_lalu_sah_dan_teraudit` | U-06 (F-04, F-05, T3, T6): tanpa alasan ditolak; keputusan sah tersimpan dan tercatat di audit. | Lulus |
| 11 | test_acceptance | U06_KeputusanWajibAlasan | `test_U06b_bukan_pemilik_tidak_boleh_memutuskan_T2` | U06b bukan pemilik tidak boleh memutuskan T2 | Lulus |
| 12 | test_acceptance | U07_PemeriksaanUnduhan | `test_U07_akses_aktif_mendapat_tautan_dan_berkas` | U-07 (F-06): pemohon dengan persetujuan aktif mendapat tautan sementara. | Lulus |
| 13 | test_acceptance | U07_PemeriksaanUnduhan | `test_U07_akses_kedaluwarsa_ditolak_T7` | U-07 (F-06, T7): persetujuan yang sudah lewat batas waktu tidak bisa dipakai. | Lulus |
| 14 | test_acceptance | U07_PemeriksaanUnduhan | `test_U07_akun_lain_tanpa_persetujuan_ditolak` | U07 akun lain tanpa persetujuan ditolak | Lulus |
| 15 | test_acceptance | U07_PemeriksaanUnduhan | `test_U07_tautan_milik_akun_lain_tidak_bisa_dipakai` | U07 tautan milik akun lain tidak bisa dipakai | Lulus |
| 16 | test_acceptance | U08_KegagalanAudit | `test_U08_keputusan_dibatalkan_jika_audit_gagal` | U-08 (F-05, T6): jika pencatatan audit gagal, keputusan tidak tersimpan (atomik). | Lulus |
| 17 | test_rules | ApiTest | `test_api_alur_permintaan_akses` | api alur permintaan akses | Lulus |
| 18 | test_rules | ApiTest | `test_api_memerlukan_login` | api memerlukan login | Lulus |
| 19 | test_rules | ApiTest | `test_api_pencarian_dan_detail` | api pencarian dan detail | Lulus |
| 20 | test_rules | AturanBisnisTest | `test_T1_dataset_terbuka_tidak_memerlukan_permintaan` | T1 dataset terbuka tidak memerlukan permintaan | Lulus |
| 21 | test_rules | AturanBisnisTest | `test_T2_keputusan_hanya_oleh_pemilik_atau_steward` | T2 keputusan hanya oleh pemilik atau steward | Lulus |
| 22 | test_rules | AturanBisnisTest | `test_T3_keputusan_wajib_alasan_dan_dijaga_constraint_basis_data` | T3 keputusan wajib alasan dan dijaga constraint basis data | Lulus |
| 23 | test_rules | AturanBisnisTest | `test_T4_terbuka_hanya_jika_metadata_valid` | T4 terbuka hanya jika metadata valid | Lulus |
| 24 | test_rules | AturanBisnisTest | `test_T5_setiap_perubahan_dataset_tercatat_provenans` | T5 setiap perubahan dataset tercatat provenans | Lulus |
| 25 | test_rules | AturanBisnisTest | `test_T6_keputusan_akses_tercatat_di_audit` | T6 keputusan akses tercatat di audit | Lulus |
| 26 | test_rules | AturanBisnisTest | `test_T7_akses_berakhir_sesuai_batas_waktu` | T7 akses berakhir sesuai batas waktu | Lulus |
| 27 | test_rules | DiscoveryReportTest | `test_rekap_permintaan_akses_sama_dengan_gambar_3_3` | rekap permintaan akses sama dengan gambar 3 3 | Lulus |
| 28 | test_rules | DiscoveryReportTest | `test_rekomendasi_disertai_alasan` | rekomendasi disertai alasan | Lulus |
| 29 | test_rules | JejakAuditTest | `test_audit_tidak_bisa_diubah_atau_dihapus` | audit tidak bisa diubah atau dihapus | Lulus |
| 30 | test_rules | JejakAuditTest | `test_basis_data_menolak_update_dan_delete_langsung` | Walaupun aplikasi dilewati (SQL langsung), trigger basis data menolak perubahan. | Lulus |
| 31 | test_rules | OutboxTest | `test_hanya_steward_yang_dapat_mengkurasi` | hanya steward yang dapat mengkurasi | Lulus |
| 32 | test_rules | OutboxTest | `test_outbox_menghasilkan_notifikasi_dan_publikasi_rin` | outbox menghasilkan notifikasi dan publikasi rin | Lulus |
| 33 | test_rules | OutboxTest | `test_perlu_revisi_wajib_catatan` | perlu revisi wajib catatan | Lulus |
| 34 | test_architecture | ArsitekturTest | `test_hanya_modul_integrasi_yang_memanggil_jaringan` | hanya modul integrasi yang memanggil jaringan | Lulus |
| 35 | test_architecture | ArsitekturTest | `test_modul_baca_saja_tidak_menulis_data` | modul baca saja tidak menulis data | Lulus |
| 36 | test_architecture | ArsitekturTest | `test_views_tidak_menulis_model_modul_lain` | View hanya memanggil facade (services); penulisan data ada di services.py. | Lulus |

Log lengkap:

```
erbuka_hanya_jika_metadata_valid) ... ok
test_T5_setiap_perubahan_dataset_tercatat_provenans (tests.test_rules.AturanBisnisTest.test_T5_setiap_perubahan_dataset_tercatat_provenans) ... ok
test_T6_keputusan_akses_tercatat_di_audit (tests.test_rules.AturanBisnisTest.test_T6_keputusan_akses_tercatat_di_audit) ... ok
test_T7_akses_berakhir_sesuai_batas_waktu (tests.test_rules.AturanBisnisTest.test_T7_akses_berakhir_sesuai_batas_waktu) ... ok
test_rekap_permintaan_akses_sama_dengan_gambar_3_3 (tests.test_rules.DiscoveryReportTest.test_rekap_permintaan_akses_sama_dengan_gambar_3_3) ... ok
test_rekomendasi_disertai_alasan (tests.test_rules.DiscoveryReportTest.test_rekomendasi_disertai_alasan) ... ok
test_audit_tidak_bisa_diubah_atau_dihapus (tests.test_rules.JejakAuditTest.test_audit_tidak_bisa_diubah_atau_dihapus) ... ok
test_basis_data_menolak_update_dan_delete_langsung (tests.test_rules.JejakAuditTest.test_basis_data_menolak_update_dan_delete_langsung)
Walaupun aplikasi dilewati (SQL langsung), trigger basis data menolak perubahan. ... ok
test_hanya_steward_yang_dapat_mengkurasi (tests.test_rules.OutboxTest.test_hanya_steward_yang_dapat_mengkurasi) ... ok
test_outbox_menghasilkan_notifikasi_dan_publikasi_rin (tests.test_rules.OutboxTest.test_outbox_menghasilkan_notifikasi_dan_publikasi_rin) ... ok
test_perlu_revisi_wajib_catatan (tests.test_rules.OutboxTest.test_perlu_revisi_wajib_catatan) ... ok
test_hanya_modul_integrasi_yang_memanggil_jaringan (tests.test_architecture.ArsitekturTest.test_hanya_modul_integrasi_yang_memanggil_jaringan) ... ok
test_modul_baca_saja_tidak_menulis_data (tests.test_architecture.ArsitekturTest.test_modul_baca_saja_tidak_menulis_data) ... ok
test_views_tidak_menulis_model_modul_lain (tests.test_architecture.ArsitekturTest.test_views_tidak_menulis_model_modul_lain)
View hanya memanggil facade (services); penulisan data ada di services.py. ... ok

----------------------------------------------------------------------
Ran 36 tests in 30.482s

OK
Destroying test database for alias 'default' ('file:memorydb_default?mode=memory&cache=shared')...
Found 36 test(s).
Operations to perform:
  Synchronize unmigrated apps: humanize, messages, rest_framework, staticfiles
  Apply all migrations: access, admin, audit, auth, catalog, contenttypes, curation, identity, integrations, notifications, provenance, registry, sessions
Synchronizing apps without migrations:
  Creating tables...
    Running deferred SQL...
Running migrations:
  Applying registry.0001_initial... OK
  Applying contenttypes.0001_initial... OK
  Applying contenttypes.0002_remove_content_type_name... OK
  Applying auth.0001_initial... OK
  Applying auth.0002_alter_permission_name_max_length... OK
  Applying auth.0003_alter_user_email_max_length... OK
  Applying auth.0004_alter_user_username_opts... OK
  Applying auth.0005_alter_user_last_login_null... OK
  Applying auth.0006_require_contenttypes_0002... OK
  Applying auth.0007_alter_validators_add_error_messages... OK
  Applying auth.0008_alter_user_username_max_length... OK
  Applying auth.0009_alter_user_last_name_max_length... OK
  Applying auth.0010_alter_group_name_max_length... OK
  Applying auth.0011_update_proxy_permissions... OK
  Applying auth.0012_alter_user_first_name_max_length... OK
  Applying identity.0001_initial... OK
  Applying catalog.0001_initial... OK
  Applying access.0001_initial... OK
  Applying access.0002_initial... OK
  Applying admin.0001_initial... OK
  Applying admin.0002_logentry_remove_auto_add... OK
  Applying admin.0003_logentry_add_action_flag_choices... OK
  Applying audit.0001_initial... OK
  Applying audit.0002_initial... OK
  Applying audit.0003_audit_append_only_trigger... OK
  Applying curation.0001_initial... OK
  Applying curation.0002_initial... OK
  Applying integrations.0001_initial... OK
  Applying notifications.0001_initial... OK
  Applying provenance.0001_initial... OK
  Applying sessions.0001_initial... OK
System check identified no issues (0 silenced).
```
