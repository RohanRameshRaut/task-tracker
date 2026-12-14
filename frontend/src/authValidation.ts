export function validateEmail(email:string):string|null{
 if(!email)return "Enter your email address.";
 if(email.length>254||!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(email))return "Enter a valid email address (for example, you@example.com).";
 return null;
}
export function validatePassword(password:string):string|null{
 if(password.length<8)return "Use at least 8 characters.";
 if(password.length>128)return "Use 128 characters or fewer.";
 if(!/[A-Za-z]/.test(password)||!/[0-9]/.test(password))return "Include at least one letter and one number.";
 return null;
}
