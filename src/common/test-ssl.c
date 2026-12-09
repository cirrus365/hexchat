/* Regression tests for TLS peer identity verification. */
#include <string.h>
#include <glib.h>
#include <openssl/ssl.h>
#include <openssl/x509v3.h>
#include "ssl.h"

/* The other functions in ssl.c use this utility; identity checks do not. */
void
safe_strcpy (char *dest, const char *src, int bytes_left)
{
	if (bytes_left > 0)
		g_strlcpy (dest, src, bytes_left);
}

static X509 *
make_cert (const char *common_name, const char *subject_alt_names)
{
	X509 *cert = X509_new ();
	X509_NAME *subject;
	X509_EXTENSION *extension;

	g_assert (cert != NULL);
	subject = X509_get_subject_name (cert);
	if (common_name)
		g_assert_cmpint (X509_NAME_add_entry_by_txt (subject, "CN", MBSTRING_ASC,
			(const unsigned char *)common_name, -1, -1, 0), ==, 1);
	if (subject_alt_names)
	{
		extension = X509V3_EXT_conf_nid (NULL, NULL, NID_subject_alt_name,
			(char *)subject_alt_names);
		g_assert (extension != NULL);
		g_assert_cmpint (X509_add_ext (cert, extension, -1), ==, 1);
		X509_EXTENSION_free (extension);
	}
	return cert;
}

static void
check (const char *cn, const char *sans, const char *host, gboolean expected)
{
	X509 *cert = make_cert (cn, sans);
	g_assert_cmpint (_SSL_check_hostname (cert, host) == 0, ==, expected);
	X509_free (cert);
}

static void
test_hostname (void)
{
	check ("irc.example.org", "DNS:other.example.org", "irc.example.org", FALSE);
	check ("other.example.org", "DNS:irc.example.org", "irc.example.org", TRUE);
	check ("irc.example.org", NULL, "irc.example.org", TRUE);
	check ("irc.example.org", NULL, "other.example.org", FALSE);
	check (NULL, "DNS:*.example.org", "irc.example.org", TRUE);
	check (NULL, "DNS:*.example.org", "a.b.example.org", FALSE);
	check ("127.0.0.1", "IP:127.0.0.2", "127.0.0.1", FALSE);
	check (NULL, "IP:127.0.0.1", "127.0.0.1", TRUE);
	check ("127.0.0.1", NULL, "127.0.0.1", FALSE);
}

static void
test_certificate_fields (void)
{
	char name[512] = "";
	char *fields[13];
	int i;

	for (i = 0; i < 20; i++)
	{
		char field[32];
		g_snprintf (field, sizeof (field), "/FIELD%d=value", i);
		g_strlcat (name, field, sizeof (name));
	}
	fields[12] = name;
	_SSL_split_cert_name (name, fields);
	for (i = 0; i < 11; i++)
		g_assert (fields[i] != NULL);
	g_assert (fields[11] == NULL);
	g_assert (fields[12] == name);
}

static void
test_certificate_bundle (void)
{
	SSL_CTX *ctx = SSL_CTX_new (TLS_client_method ());
	char *error;

	g_assert (ctx != NULL);
	g_setenv ("HEXCHAT_CERT_FILE", "/nonexistent/hexchat-test-ca.pem", TRUE);
	error = _SSL_set_verify (ctx, NULL);
	g_assert (error != NULL);
	g_unsetenv ("HEXCHAT_CERT_FILE");
	SSL_CTX_free (ctx);
}

int
main (int argc, char **argv)
{
	g_test_init (&argc, &argv, NULL);
	g_test_add_func ("/tls/hostname", test_hostname);
	g_test_add_func ("/tls/certificate-fields", test_certificate_fields);
	g_test_add_func ("/tls/certificate-bundle", test_certificate_bundle);
	return g_test_run ();
}
